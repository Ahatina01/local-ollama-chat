import importlib.util
from pathlib import Path
import tempfile
import unittest

P = Path(__file__).resolve().parents[1] / 'scripts' / 'summarize.py'
spec = importlib.util.spec_from_file_location('summary_script', P)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class SummaryTests(unittest.TestCase):
    def test_chunks_preserve_text_with_overlap(self):
        original = 'first sentence. ' * 300
        chunks = s.split_text(original, max_chars=400, overlap=40)
        self.assertTrue(all(0 < len(x) <= 400 for x in chunks))
        self.assertGreater(len(chunks), 3)
        self.assertTrue(chunks[0].startswith('first'))
        self.assertTrue(chunks[-1].endswith('sentence. '))

    def test_urls_local_only(self):
        for url in ['http://evil.example:11434', 'https://127.0.0.1:11434',
                    'http://127.0.0.1.evil:11434', 'http://user:pass@localhost:11434']:
            with self.subTest(url=url), self.assertRaises(ValueError):
                s.validate_ollama_url(url)
        self.assertEqual(s.validate_ollama_url('http://127.0.0.1:11434/'), 'http://127.0.0.1:11434')

    def test_empty(self):
        self.assertEqual(s.split_text(''), [])
        with self.assertRaises(ValueError):
            s.summarize_text('', model='x', url='http://localhost:11434', call=lambda *x: 'ok')

    def test_fake_model_pipeline(self):
        calls = []
        def fake(url, model, system, prompt):
            calls.append((system, prompt))
            return 'Факт: абзац A [фрагмент 1]'
        result = s.summarize_text('Абзац A.\n' * 1400, model='fake', url='http://localhost:11434', call=fake)
        self.assertIn('Факт:', result)
        self.assertGreater(len(calls), 2)

    def test_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'lecture.txt'
            p.write_text('Текст лекции ' * 60, encoding='utf-8')
            self.assertEqual(s.main(['--input', str(p), '--dry-run']), 0)


if __name__ == '__main__':
    unittest.main()
