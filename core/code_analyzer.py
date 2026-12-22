
import ast
import re
from pathlib import PurePosixPath


class CodeAnalyzer:

    def analyze_python(self, content):

        result = {
            "functions": [],
            "classes": [],
            "imports": [],
            "calls": [],
            "routes": []
        }

        try:
            tree = ast.parse(content)

        except SyntaxError:
            return result

        for node in ast.walk(tree):

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):

                result["functions"].append({
                    "name": node.name,
                    "line": node.lineno
                })

                for decorator in node.decorator_list:

                    value = ast.unparse(decorator)

                    if any(x in value for x in [
                        ".route(", ".get(", ".post(",
                        ".put(", ".delete(", ".patch("
                    ]):
                        result["routes"].append(value)

            elif isinstance(node, ast.ClassDef):

                result["classes"].append({
                    "name": node.name,
                    "line": node.lineno
                })

            elif isinstance(node, ast.Import):

                for alias in node.names:
                    result["imports"].append(alias.name)

            elif isinstance(node, ast.ImportFrom):

                module = "." * node.level + (node.module or "")

                result["imports"].append(module)

                for alias in node.names:
                    separator = "" if module.endswith(".") else "."
                    result["imports"].append(
                        module + separator + alias.name
                    )

            elif isinstance(node, ast.Call):

                result["calls"].append(
                    ast.unparse(node.func)
                )

        result["imports"] = sorted(set(result["imports"]))
        result["calls"] = sorted(set(result["calls"]))

        return result

    def analyze_javascript(self, content):

        functions = re.findall(
            r"\bfunction\s+(\w+)\s*\(",
            content
        )

        arrow_functions = re.findall(
            r"(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?(?:\([^)]*\)|\w+)\s*=>",
            content
        )

        classes = re.findall(
            r"\bclass\s+(\w+)",
            content
        )

        imports = re.findall(
            r"""(?:from\s*|import\s*|require\s*\(\s*|import\s*\(\s*)['"]([^'"]+)['"]""",
            content
        )

        routes = re.findall(
            r"""(?:app|router)\.(?:get|post|put|delete|patch)\s*\(\s*['"]([^'"]+)['"]""",
            content
        )

        calls = re.findall(
            r"\b([A-Za-z_$][\w$.]*)\s*\(",
            content
        )

        return {
            "functions": sorted(set(functions + arrow_functions)),
            "classes": sorted(set(classes)),
            "imports": sorted(set(imports)),
            "calls": sorted(set(calls)),
            "routes": sorted(set(routes))
        }

    def analyze(self, files):

        analysis = {}

        for path, content in files.items():

            extension = PurePosixPath(path).suffix.lower()

            if extension == ".py":
                result = self.analyze_python(content)

            elif extension in {".js", ".jsx", ".ts", ".tsx"}:
                result = self.analyze_javascript(content)

            else:
                result = {
                    "functions": [],
                    "classes": [],
                    "imports": [],
                    "calls": [],
                    "routes": []
                }

            result["lines_of_code"] = len(content.splitlines())

            analysis[path] = result

        print(f"Analyzed {len(analysis)} files")

        return analysis
