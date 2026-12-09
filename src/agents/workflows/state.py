from __future__ import annotations
import json
import re
import threading
from typing import Dict, List, Any, Optional, Union


class WorkflowStateContainer:
    """
    Structured typed state container for workflow executions.
    Supports:
      - Setting and retrieving node outputs (structured dict/list, parsed JSON, or raw text)
      - Dynamic variable storage
      - Thread-safe updates
      - JSON path resolution with syntax:
          {{nodes.node_id.data.path.to.field}}
          {{nodes.node_id.articles[0].title}}
          {{variables.my_var}}
      - Safe nested dict/list traversal without exceptions on missing keys or out-of-bound indices
      - Preservation of structured types and JSON syntax without truncation
    """

    def __init__(self, initial_state: Optional[Dict[str, Any]] = None):
        self._lock = threading.RLock()
        self._nodes: Dict[str, Any] = {}
        self._variables: Dict[str, Any] = {}
        self._raw_outputs: Dict[str, Any] = {}

        if initial_state and isinstance(initial_state, dict):
            if "nodes" in initial_state and isinstance(initial_state["nodes"], dict):
                self._nodes.update(initial_state["nodes"])
            if "variables" in initial_state and isinstance(initial_state["variables"], dict):
                self._variables.update(initial_state["variables"])

    def set_node_output(self, node_id: str, data_or_text: Any) -> None:
        """
        Stores output for a node. If output is a JSON string or markdown-wrapped JSON,
        it automatically parses it into a dict/list for structured access.
        """
        with self._lock:
            self._raw_outputs[node_id] = data_or_text
            if data_or_text is None:
                self._nodes[node_id] = None
                return

            if isinstance(data_or_text, (dict, list)):
                self._nodes[node_id] = data_or_text
                return

            if isinstance(data_or_text, str):
                text_clean = data_or_text.strip()
                # Check for markdown code blocks (```json ... ```)
                m = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text_clean)
                candidate = m.group(1).strip() if m else text_clean

                if (candidate.startswith("{") and candidate.endswith("}")) or (candidate.startswith("[") and candidate.endswith("]")):
                    try:
                        parsed = json.loads(candidate)
                        self._nodes[node_id] = parsed
                        return
                    except Exception:
                        pass

                self._nodes[node_id] = data_or_text
                return

            # Primitives (int, float, bool)
            self._nodes[node_id] = data_or_text

    def get_node_output(self, node_id: str, default: Any = None) -> Any:
        with self._lock:
            return self._nodes.get(node_id, default)

    def get_raw_output(self, node_id: str, default: Any = None) -> Any:
        with self._lock:
            return self._raw_outputs.get(node_id, default)

    def set_variable(self, name: str, value: Any) -> None:
        with self._lock:
            self._variables[name] = value

    def get_variable(self, name: str, default: Any = None) -> Any:
        with self._lock:
            return self._variables.get(name, default)

    def get_all_nodes(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._nodes)

    def get_all_variables(self) -> Dict[str, Any]:
        with self._lock:
            return dict(self._variables)

    def to_dict(self) -> Dict[str, Any]:
        """Serializes current container state to a structured dictionary."""
        with self._lock:
            return {
                "nodes": dict(self._nodes),
                "variables": dict(self._variables),
            }

    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> WorkflowStateContainer:
        """Instantiates a WorkflowStateContainer from serialized state data."""
        return cls(initial_state=data)

    def resolve_json_path(self, expression: str, default: Any = None) -> Any:
        """
        Resolves a path expression like:
          nodes.search_node.articles[0].title
          nodes.search_node.data.articles[0].title
          variables.query
        Supports both bare paths and {{...}} wrapped expressions.
        Safely returns `default` if any key or index does not exist.
        """
        if not expression or not isinstance(expression, str):
            return default

        clean_expr = expression.strip()
        if clean_expr.startswith("{{") and clean_expr.endswith("}}"):
            clean_expr = clean_expr[2:-2].strip()

        if not clean_expr:
            return default

        # Tokenize path: supports dot access, bracket string indices, and bracket integer indices
        pattern = re.compile(r'\[(?:\'([^\']*)\'|"([^"]*)"|(-?\d+))\]|([^.\[\]]+)')
        matches = pattern.findall(clean_expr)
        if not matches:
            return default

        tokens: List[Union[str, int]] = []
        for g_sq, g_dq, g_num, g_ident in matches:
            if g_sq:
                tokens.append(g_sq)
            elif g_dq:
                tokens.append(g_dq)
            elif g_num:
                tokens.append(int(g_num))
            elif g_ident:
                val = g_ident.strip()
                tokens.append(val)

        if not tokens:
            return default

        with self._lock:
            t0 = tokens[0]
            if t0 == "nodes":
                current = self._nodes
                remaining = tokens[1:]
            elif t0 in ("variables", "vars"):
                current = self._variables
                remaining = tokens[1:]
            elif isinstance(t0, str) and t0 in self._nodes:
                current = self._nodes[t0]
                remaining = tokens[1:]
            elif isinstance(t0, str) and t0 in self._variables:
                current = self._variables[t0]
                remaining = tokens[1:]
            else:
                return default

            for token in remaining:
                if current is None:
                    return default

                # Handle .data accessor if user specified .data but the node output is directly the payload
                if token == "data":
                    if isinstance(current, dict) and "data" in current:
                        current = current["data"]
                        continue
                    else:
                        # Virtual accessor: retain current payload
                        continue

                # Handle virtual output/text/result accessors
                if token in ("output", "text", "result"):
                    if isinstance(current, dict) and token in current:
                        current = current[token]
                        continue
                    elif not isinstance(current, (dict, list)):
                        continue

                if isinstance(current, dict):
                    if token in current:
                        current = current[token]
                    elif isinstance(token, int) and str(token) in current:
                        current = current[str(token)]
                    elif isinstance(token, str) and token.lstrip('-').isdigit() and int(token) in current:
                        current = current[int(token)]
                    else:
                        return default

                elif isinstance(current, list):
                    idx: Optional[int] = None
                    if isinstance(token, int):
                        idx = token
                    elif isinstance(token, str) and (token.isdigit() or (token.startswith('-') and token[1:].isdigit())):
                        idx = int(token)

                    if idx is not None and -len(current) <= idx < len(current):
                        current = current[idx]
                    else:
                        return default

                else:
                    # Current is a primitive type (str, int, float, bool)
                    return default

            return current

    def resolve_value(self, expression_or_text: Any, default: Any = None) -> Any:
        """
        Resolves placeholders across arbitrary data structures (str, dict, list).
        - If string is strictly an expression `{{...}}`, returns the resolved typed value directly.
        - If string contains embedded expressions, performs template replacement preserving JSON syntax.
        - If dict or list, recursively resolves placeholders.
        """
        if expression_or_text is None:
            return None

        if isinstance(expression_or_text, dict):
            return {k: self.resolve_value(v, default=default) for k, v in expression_or_text.items()}

        if isinstance(expression_or_text, list):
            return [self.resolve_value(item, default=default) for item in expression_or_text]

        if not isinstance(expression_or_text, str):
            return expression_or_text

        text = expression_or_text.strip()

        # Check for single complete placeholder: e.g. {{nodes.search_node.articles}}
        single_match = re.fullmatch(r'\{\{\s*([^}]+?)\s*\}\}', text)
        if single_match:
            path_expr = single_match.group(1).strip()
            return self.resolve_json_path(path_expr, default=default)

        # Check if text contains any {{...}} placeholders
        if "{{" in text and "}}" in text:
            def _replace_placeholder(match: re.Match) -> str:
                path_expr = match.group(1).strip()
                val = self.resolve_json_path(path_expr, default=None)
                if val is None:
                    return ""
                if isinstance(val, (dict, list)):
                    return json.dumps(val, ensure_ascii=False)
                return str(val)

            return re.sub(r'\{\{\s*([^}]+?)\s*\}\}', _replace_placeholder, expression_or_text)

        return expression_or_text
