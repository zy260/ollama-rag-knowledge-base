"""
文档处理模块 - 支持多种文档格式的解析和分块
"""
import os
from pathlib import Path
from typing import List, Dict
from dataclasses import dataclass


@dataclass
class DocumentChunk:
    """文档分块数据结构"""
    content: str
    source: str
    page: int = 0
    metadata: dict = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class DocumentProcessor:
    """文档处理器"""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_file(self, file_path: str) -> List[DocumentChunk]:
        """根据文件类型选择合适的处理方法"""
        path = Path(file_path)
        suffix = path.suffix.lower()

        processors = {
            '.pdf': self._process_pdf,
            '.txt': self._process_text,
            '.md': self._process_text,
            '.docx': self._process_docx,
            '.html': self._process_html,
            '.htm': self._process_html,
            '.csv': self._process_csv,
        }

        processor = processors.get(suffix)
        if not processor:
            raise ValueError(f"不支持的文件格式: {suffix}")

        return processor(str(path))

    def _split_text(self, text: str, source: str, page: int = 0) -> List[DocumentChunk]:
        """将文本分割成块"""
        if not text.strip():
            return []

        chunks = []
        start = 0
        text_len = len(text)

        while start < text_len:
            end = start + self.chunk_size

            # 尝试在句子边界处分割
            if end < text_len:
                for delimiter in ['。', '！', '？', '.', '!', '?', '\n']:
                    last_delim = text.rfind(delimiter, start, end)
                    if last_delim > start:
                        end = last_delim + 1
                        break

            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(DocumentChunk(
                    content=chunk_text,
                    source=source,
                    page=page,
                    metadata={"start": start, "end": end}
                ))

            start = end - self.chunk_overlap
            if start < 0:
                start = 0
            if end >= text_len and start < text_len - self.chunk_overlap:
                break

        return chunks

    def _process_pdf(self, file_path: str) -> List[DocumentChunk]:
        """处理 PDF 文件"""
        try:
            import PyPDF2
        except ImportError:
            raise ImportError("请安装 PyPDF2: pip install PyPDF2")

        chunks = []
        with open(file_path, 'rb') as f:
            reader = PyPDF2.PdfReader(f)
            for page_num, page in enumerate(reader.pages):
                text = page.extract_text()
                if text:
                    page_chunks = self._split_text(text, file_path, page_num + 1)
                    chunks.extend(page_chunks)
        return chunks

    def _process_text(self, file_path: str) -> List[DocumentChunk]:
        """处理纯文本/Markdown 文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
        return self._split_text(text, file_path)

    def _process_docx(self, file_path: str) -> List[DocumentChunk]:
        """处理 Word 文档"""
        try:
            from docx import Document
        except ImportError:
            raise ImportError("请安装 python-docx: pip install python-docx")

        doc = Document(file_path)
        full_text = [para.text for para in doc.paragraphs]
        text = '\n'.join(full_text)
        return self._split_text(text, file_path)

    def _process_html(self, file_path: str) -> List[DocumentChunk]:
        """处理 HTML 文件"""
        try:
            from bs4 import BeautifulSoup
            import html2text
        except ImportError:
            raise ImportError("请安装 beautifulsoup4 和 html2text")

        with open(file_path, 'r', encoding='utf-8') as f:
            html_content = f.read()

        soup = BeautifulSoup(html_content, 'html.parser')
        for script in soup(["script", "style"]):
            script.decompose()

        h = html2text.HTML2Text()
        h.ignore_links = False
        h.ignore_images = True
        text = h.handle(str(soup))
        return self._split_text(text, file_path)

    def _process_csv(self, file_path: str) -> List[DocumentChunk]:
        """处理 CSV 文件"""
        import csv
        rows_text = []
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            for row in reader:
                rows_text.append(' | '.join(row))
        text = '\n'.join(rows_text)
        return self._split_text(text, file_path)


def validate_file_extension(filename: str, allowed_extensions: set) -> bool:
    """验证文件扩展名"""
    return Path(filename).suffix.lower().lstrip('.') in allowed_extensions
