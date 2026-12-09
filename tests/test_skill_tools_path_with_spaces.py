import os
from src.api.tools.skill_tools import _redirect_home_paths_to_temp


def test_redirect_home_paths_preserves_existing_quoted_path_with_spaces(tmp_path):
    home = os.path.expanduser("~")
    existing_pdf = "/Users/dmhoang/Downloads/Superagency What Could Possible Go Right with our AI Future.pdf"
    if not os.path.exists(existing_pdf):
        # Fallback to an existing file under ~ or skip specific path check
        existing_pdf = os.path.join(home, ".zshrc")
    args = f'write-request --input "{existing_pdf}" --target-lang "vi"'
    out = _redirect_home_paths_to_temp(args, str(tmp_path))
    assert out == args


def test_redirect_home_paths_redirects_missing_quoted_path_with_spaces(tmp_path):
    home = os.path.expanduser("~")
    missing_pdf = os.path.join(home, "nonexistent dir with spaces", "my book.pdf")
    args = f'write-request --input "{missing_pdf}" --target-lang "vi"'
    out = _redirect_home_paths_to_temp(args, str(tmp_path))
    expected_target = os.path.abspath(os.path.join(str(tmp_path), "temp", "nonexistent dir with spaces", "my book.pdf"))
    assert f'--input "{expected_target}"' in out
    assert '--target-lang "vi"' in out
