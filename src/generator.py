# src/generator.py
import os
from typing import List, Dict, Any
from google.genai import types
from google.genai import client as genai_client
from dotenv import load_dotenv

load_dotenv()


def _create_gemini_client() -> genai_client.Client:
    """Create and return a Gemini client with API key from environment."""
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment variables")

    return genai_client.Client(api_key=api_key)


def _format_citation(chunk: Dict[str, Any], repo_url: str) -> str:
    """Format a citation for a chunk."""
    file_path = chunk['file_path']
    start_line = chunk['start_line']
    end_line = chunk['end_line']
    scope = chunk['scope_breadcrumb']
    return f"[{file_path}:{start_line}-{end_line}]"


def _create_github_url(repo_url: str, file_path: str, start_line: int, end_line: int) -> str:
    """Create a direct GitHub URL to specific lines in a file."""
    # Normalize base repo URL: strip trailing slash and .git suffix
    if repo_url.endswith('.git'):
        repo_url = repo_url[:-4]
    repo_url = repo_url.rstrip('/')

    # If the repo_url is already a full HTTP(S) URL, use it as the base directly;
    # otherwise treat it as an owner/repo shorthand and prefix with github.com.
    if repo_url.startswith('http://') or repo_url.startswith('https://'):
        base = repo_url
    else:
        base = f"https://github.com/{repo_url}"

    github_url = f"{base}/blob/HEAD/{file_path}"

    # Add line numbers if range is available
    if start_line == end_line:
        github_url += f"#L{start_line}"
    else:
        github_url += f"#L{start_line}-L{end_line}"

    return github_url


def generate_answer(
    question: str,
    chunks: List[Dict[str, Any]],
    repo_url: str,
    model: str = "gemini-3.5-flash-lite"
) -> Dict[str, Any]:
    """Generate an answer using Gemini with citations to retrieved chunks."""
    gemini_client = _create_gemini_client()

    # Format chunks for context
    chunk_contexts = []
    citations = []

    for chunk in chunks:
        # Format citation
        citation = _format_citation(chunk, repo_url)
        github_url = _create_github_url(repo_url, chunk['file_path'],
                                      chunk['start_line'], chunk['end_line'])

        chunk_contexts.append(f"\n=== {citation} ===\n{chunk['code']}\n")

        citations.append({
            'file_path': chunk['file_path'],
            'start_line': chunk['start_line'],
            'end_line': chunk['end_line'],
            'scope_breadcrumb': chunk['scope_breadcrumb'],
            'code': chunk['code'],
            'github_url': github_url
        })

    # Create prompt for Gemini
    system_prompt = """You are an AI assistant that answers questions about code repositories using only the provided code chunks.

Rules:
1. Answer ONLY using the information from the provided code chunks.
2. If the answer is not found in the chunks, explicitly state "I don't have enough information in the retrieved chunks to answer this question."
3. Include inline citations in your answer using the format [file_path:start_line-end_line]
4. Don't hallucinate or make up code or facts not in the chunks.
5. Be concise but thorough in your explanations.
6. Use the provided GitHub URLs in citations to link to the exact code sections.
"""

    user_prompt = f"""Question: {question}

Code Chunks:
{''.join(chunk_contexts)}

Answer:"""

    try:
        response = gemini_client.models.generate_content(
            model=model,
            contents=user_prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.1,
                max_output_tokens=2048,
            )
        )

        answer_text = response.text

        # Extract inline citations from the answer and format them
        import re
        citation_pattern = r'\[(.*?)\]'
        inline_citations = re.findall(citation_pattern, answer_text)

        # Clean up answer formatting
        answer_text = answer_text.strip()

        return {
            'answer': answer_text,
            'citations': citations,
            'inline_citations': inline_citations,
            'sources_used': len(chunks) > 0
        }
    except Exception as e:
        return {
            'answer': f"I encountered an error generating the answer: {str(e)}",
            'citations': citations,
            'inline_citations': [],
            'sources_used': len(chunks) > 0,
            'error': str(e)
        }