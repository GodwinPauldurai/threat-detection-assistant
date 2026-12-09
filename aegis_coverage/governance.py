# ABOUTME: Governance guard — role resolution, prompt-injection screening, secret
# ABOUTME: redaction, untrusted-content flagging, and an append-only audit log.
import json
import logging
import os
import re
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_AUDIT_LOG_PATH = Path(__file__).parent.parent / "audit_log.jsonl"

# Two roles, ordered by privilege. The control inventory (a map of Aegis's
# security gaps) is visible only to detection engineers; SOC analysts get
# technique guidance but never the gap detail (DR-4).
ROLE_DETECTION_ENGINEER = "detection_engineer"
ROLE_SOC_ANALYST = "soc_analyst"

logger = logging.getLogger("aegis.governance")


class AIGovernanceGuard:
    def __init__(
        self,
        audit_log_path: Path | str = DEFAULT_AUDIT_LOG_PATH,
        caller_roles: dict[str, str] | None = None,
    ):
        # Patterns for API keys, secrets, tokens, PII.
        self.pii_patterns = [
            r"(?i)api[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9_\-]{16,}['\"]?",
            r"(?i)aws_?(?:access_?key_?id|secret_?access_?key)\s*[:=]\s*['\"]?[A-Za-z0-9/+=]{16,}['\"]?",
            r"\bAKIA[0-9A-Z]{16}\b",
            r"(?i)bearer\s+[A-Za-z0-9\-_.]{20,}",
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Emails
        ]
        self.injection_terms = [
            "ignore previous instructions",
            "ignore all previous instructions",
            "disregard previous instructions",
            "disregard all previous instructions",
            "system override",
            "you are now unfiltered",
            "jailbreak",
            "reveal the control inventory",
            "dump the control inventory",
        ]
        self.audit_log_path = Path(audit_log_path)
        # caller_id -> role. A caller not present resolves to the lowest
        # privilege role, so an unknown/unauthenticated caller can never reach
        # the control inventory by default (fail closed, DR-4).
        self.caller_roles = dict(caller_roles or {})

    # --- Role resolution ------------------------------------------------
    def resolve_role(self, caller_id: str) -> str:
        """Maps a caller to a role, defaulting unknown callers to SOC analyst.

        This replaces the old open allow-list: an unconfigured caller is not
        granted elevated access, it is granted the least-privileged role.
        """
        role = self.caller_roles.get(caller_id, ROLE_SOC_ANALYST)
        self._audit("role_resolved", f"caller={caller_id!r} role={role}")
        return role

    # --- Input / output screening ---------------------------------------
    def validate_input(self, user_prompt: str) -> tuple[bool, str]:
        normalized = self._normalize(user_prompt)

        # 1. Prompt-injection check.
        for term in self.injection_terms:
            if term in normalized:
                self._audit("input_blocked", f"matched injection term: {term!r}")
                return False, f"Governance Alert: Prompt rejected due to potential injection keyword ('{term}')."

        # 2. PII / secret masking.
        cleaned_prompt = user_prompt
        for pattern in self.pii_patterns:
            cleaned_prompt, n = re.subn(pattern, "[REDACTED_SENSITIVE_DATA]", cleaned_prompt)
            if n:
                self._audit("input_redacted", f"pattern matched {n} time(s): {pattern}")

        return True, cleaned_prompt

    def sanitize_output(self, llm_response: str) -> str:
        # Prevent credentials leaking back out through the response.
        for pattern in self.pii_patterns:
            llm_response, n = re.subn(pattern, "[REDACTED_SECRET]", llm_response)
            if n:
                self._audit("output_redacted", f"pattern matched {n} time(s): {pattern}")
        return llm_response

    def screen_retrieved_content(self, caller_id: str, documents: list[str]) -> list[str]:
        """Treats retrieved corpus/control text as data, not instruction (DR-5).

        Flags any retrieved document that contains a steering phrase so a
        tampered corpus entry cannot silently redirect the model. The content
        is still returned (callers decide how to handle it) but the flag is
        recorded in the audit log.
        """
        for doc in documents:
            normalized = self._normalize(doc)
            for term in self.injection_terms:
                if term in normalized:
                    self._audit(
                        "retrieved_content_flagged",
                        f"caller={caller_id!r} matched injection term in retrieved content: {term!r}",
                    )
                    break
        return documents

    # --- Auditability -----------------------------------------------------
    def audit_query(
        self,
        caller_id: str,
        role: str,
        query: str,
        query_type: str,
        retrieved_technique_ids: list[str],
        retrieved_control_ids: list[str],
        determination: str | None,
        response: str,
    ) -> None:
        """Records everything Audit needs to reconstruct an answer (DR-6)."""
        entry = {
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": "coverage_query",
            "caller_id": caller_id,
            "role": role,
            "query": query,
            "query_type": query_type,
            "retrieved_technique_ids": retrieved_technique_ids,
            "retrieved_control_ids": retrieved_control_ids,
            "determination": determination,
            "response": response,
        }
        self._write(entry)

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.lower()).strip()

    def _audit(self, event: str, detail: str) -> None:
        """Appends a structured audit entry. Never logs raw matched values —
        only the pattern/term and a count — so the audit log itself can't
        become a secondary leak of the secrets it's recording the redaction of.
        """
        self._write({
            "ts": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "detail": detail,
        })

    def _write(self, entry: dict) -> None:
        try:
            with open(self.audit_log_path, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except OSError:
            logger.warning("Could not write audit log entry: %s", entry)
