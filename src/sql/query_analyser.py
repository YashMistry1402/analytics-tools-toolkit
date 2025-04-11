"""Analyse SQL queries for common anti-patterns and suggest improvements."""
import re
from dataclasses import dataclass
from typing import List

@dataclass
class Issue:
    severity: str  # HIGH, MEDIUM, LOW
    pattern: str
    description: str
    suggestion: str

PATTERNS = [
    (r"SELECT\s+\*", "HIGH", "SELECT *",
     "Avoid SELECT * — specify columns explicitly to reduce I/O and prevent breaking on schema changes"),
    (r"NOT\s+IN\s*\(", "HIGH", "NOT IN subquery",
     "NOT IN with NULLs returns no rows. Use NOT EXISTS or LEFT JOIN / IS NULL instead"),
    (r"LIKE\s+'%\w", "MEDIUM", "Leading wildcard LIKE",
     "LIKE '%value' cannot use indexes. Consider full-text search or reverse the pattern"),
    (r"(?i)OR\b.+?=.+?OR\b", "MEDIUM", "Multiple OR conditions",
     "Multiple ORs prevent index use. Consider UNION ALL or IN() instead"),
    (r"(?i)SELECT\b(?!.*LIMIT)", "LOW", "No LIMIT on SELECT",
     "Add LIMIT to exploratory queries to avoid returning millions of rows"),
    (r"(?i)WHERE\s+\w+\s*!=", "LOW", "!= in WHERE clause",
     "!= prevents index use in many DB engines. Rewrite with NOT IN or NOT EXISTS where possible"),
]

def analyse(sql: str) -> List[Issue]:
    issues = []
    for pattern, severity, name, suggestion in PATTERNS:
        if re.search(pattern, sql, re.IGNORECASE):
            issues.append(Issue(severity=severity, pattern=name,
                               description=f"Found: {name}", suggestion=suggestion))
    return issues

def report(sql: str) -> str:
    issues = analyse(sql)
    if not issues:
        return "✓ No common anti-patterns detected"
    lines = [f"Found {len(issues)} issue(s):\n"]
    for i in issues:
        lines.append(f"[{i.severity}] {i.pattern}")
        lines.append(f"  → {i.suggestion}\n")
    return "\n".join(lines)

if __name__ == "__main__":
    import sys
    sql = sys.stdin.read() if not sys.stdin.isatty() else input("Paste SQL: ")
    print(report(sql))
