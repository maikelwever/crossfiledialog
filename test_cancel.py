"""Exercise dialog results without requiring a desktop or external programs."""
import sys
import unittest
from unittest.mock import patch

# Select a backend that does not probe the desktop at import time.
with patch.dict(sys.modules), patch.object(sys, 'platform', 'darwin'):
    from crossfiledialog import kdialog, osascript, zenity


class DialogResults(unittest.TestCase):
    def test_single_selection(self):
        for backend in (zenity, kdialog, osascript):
            for dialog in (backend.open_file, backend.save_file, backend.choose_folder):
                with self.subTest(dialog=dialog):
                    with patch.object(backend, 'Popen') as popen, patch.object(
                            backend, 'set_last_cwd') as remember:
                        process = popen.return_value
                        process.returncode = 0 if backend is osascript else 1
                        process.communicate.return_value = (b'', b'')
                        self.assertIsNone(dialog(start_dir=None))
                        remember.assert_not_called()

                        process.returncode = 0
                        process.communicate.return_value = (b'/a path/file\n', b'')
                        self.assertEqual(dialog(), '/a path/file')
                        remember.assert_called_once_with('/a path/file')

    def test_multiple_selection(self):
        for backend, output in (
            (zenity, b'/one|/two'), (kdialog, b'/one /two'), (osascript, b'/one, /two'),
        ):
            with self.subTest(backend=backend):
                with patch.object(backend, 'Popen') as popen, patch.object(
                        backend, 'set_last_cwd') as remember:
                    process = popen.return_value
                    process.returncode = 0 if backend is osascript else 1
                    process.communicate.return_value = (b'', b'')
                    self.assertEqual(backend.open_multiple(), [])
                    remember.assert_not_called()

                    process.returncode = 0
                    process.communicate.return_value = (output, b'')
                    self.assertEqual(backend.open_multiple(), ['/one', '/two'])
                    remember.assert_called_once_with('/one')

    def test_osascript_only_handles_user_cancellation(self):
        with patch.object(osascript, 'Popen') as popen:
            process = popen.return_value
            process.returncode = 1
            process.communicate.return_value = (b'', b'example failure')
            with self.assertRaises(osascript.OsascriptException):
                osascript.open_file()
            self.assertIn('on error number -128', popen.call_args[0][0][-1])


if __name__ == '__main__':
    unittest.main()
