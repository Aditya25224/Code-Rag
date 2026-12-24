# src/chunker.py
import hashlib
from pathlib import Path
from typing import List, Optional

from tree_sitter import Language, Parser, Node
import tree_sitter_python
import tree_sitter_javascript
import tree_sitter_typescript
import tree_sitter_cpp
import tree_sitter_java

LANGUAGE_MAP = {
    '.py': ('python', Language(tree_sitter_python.language())),
    '.js': ('javascript', Language(tree_sitter_javascript.language())),
    '.ts': ('typescript', Language(tree_sitter_typescript.language_typescript())),
    '.tsx': ('tsx', Language(tree_sitter_typescript.language_tsx())),
    '.cpp': ('cpp', Language(tree_sitter_cpp.language())),
    '.h': ('cpp', Language(tree_sitter_cpp.language())),
    '.java': ('java', Language(tree_sitter_java.language())),
}

NODE_TYPES = {
    'python': {'function_definition', 'class_definition'},
    'javascript': {'function_declaration', 'function_definition', 'class_declaration'},
    'typescript': {'function_declaration', 'function_definition', 'class_declaration'},
    'tsx': {'function_declaration', 'function_definition', 'class_declaration'},
    'cpp': {'function_definition', 'method_declaration', 'class_specifier'},
    'java': {'method_declaration', 'class_declaration'},
}

HEADER_FMT = '# File: {path} | Scope: {scope}'


def _extract_node_name(node: Node, source: bytes) -> Optional[str]:
    name_node = node.child_by_field_name('name')
    if name_node:
        name_bytes = source[name_node.start_byte:name_node.end_byte]
        return name_bytes.decode('utf-8', errors='ignore')
    for child in node.children:
        if child.type == 'identifier':
            return source[child.start_byte:child.end_byte].decode('utf-8', errors='ignore')
    return None


def _chunk_node(
    node: Node,
    source: bytes,
    file_path: str,
    symbol_stack: List[str],
) -> List[dict]:
    ext = Path(file_path).suffix.lower()
    lang = PATH_EXT_LOOKUP.get(ext)
    if not lang:
        return []

    chunks = []

    for child in node.children:
        if child.type in NODE_TYPES[lang]:
            name = _extract_node_name(child, source)
            new_stack = symbol_stack + [name] if name else symbol_stack

            start_line = child.start_point[0] + 1
            end_line = child.end_point[0] + 1
            code_text = source[child.start_byte:child.end_byte].decode('utf-8', errors='ignore')
            code_len = len(code_text)

            breadcrumb = ' > '.join([file_path] + [s for s in new_stack if s])
            header = HEADER_FMT.format(path=file_path, scope=breadcrumb)

            if code_len <= 1500:
                chunk_code = f'{header}\n{code_text}'
                chunk_id = hashlib.sha256(f'{file_path}:{start_line}:{chunk_code}'.encode()).hexdigest()[:16]
                chunks.append({
                    'chunk_id': chunk_id,
                    'file_path': file_path,
                    'language': lang,
                    'symbol_name': name,
                    'scope_breadcrumb': breadcrumb,
                    'start_line': start_line,
                    'end_line': end_line,
                    'code': chunk_code,
                })
            else:
                inner = _chunk_node(child, source, file_path, new_stack)
                chunks.extend(inner)
        else:
            chunks.extend(_chunk_node(child, source, file_path, symbol_stack))
    return chunks


def parse_file(file_path: Path, repo_root: Path) -> List[dict]:
    ext = file_path.suffix.lower()
    entry = LANGUAGE_MAP.get(ext)
    if not entry:
        return []
    language_name, language_obj = entry

    # Calculate clean, forward-slash relative path
    rel_path = file_path.relative_to(repo_root).as_posix()

    source_bytes = file_path.read_bytes()
    parser = Parser(language_obj)
    tree = parser.parse(source_bytes)

    return _chunk_node(tree.root_node, source_bytes, rel_path, [])


PATH_EXT_LOOKUP = {ext: lang for ext, (lang, _) in LANGUAGE_MAP.items()}
