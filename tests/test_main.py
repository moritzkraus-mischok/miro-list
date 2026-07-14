import csv
from unittest.mock import MagicMock

import pytest
import requests

import main


class TestGetApiKey:
    def test_returns_env_var_when_set(self, monkeypatch):
        monkeypatch.setenv("MIRO_API_KEY", "env-token")
        # keyring must not be consulted when the env var is present
        monkeypatch.setattr(
            main.keyring,
            "get_password",
            lambda *a, **k: pytest.fail("keyring should not be called"),
        )
        assert main.get_api_key() == "env-token"

    def test_falls_back_to_keyring(self, monkeypatch):
        monkeypatch.delenv("MIRO_API_KEY", raising=False)
        monkeypatch.setattr(
            main.keyring, "get_password", lambda service, name: "keyring-token"
        )
        assert main.get_api_key() == "keyring-token"

    def test_env_var_takes_precedence_over_keyring(self, monkeypatch):
        monkeypatch.setenv("MIRO_API_KEY", "env-token")
        monkeypatch.setattr(
            main.keyring, "get_password", lambda service, name: "keyring-token"
        )
        assert main.get_api_key() == "env-token"

    def test_raises_when_no_key_available(self, monkeypatch):
        monkeypatch.delenv("MIRO_API_KEY", raising=False)
        monkeypatch.setattr(main.keyring, "get_password", lambda service, name: None)
        with pytest.raises(Exception, match="MIRO_API_KEY not defined"):
            main.get_api_key()


def _make_response(payload):
    resp = MagicMock()
    resp.json.return_value = payload
    resp.raise_for_status.return_value = None
    return resp


class TestFetchBoards:
    @pytest.fixture(autouse=True)
    def _stub_api_key(self, monkeypatch):
        monkeypatch.setattr(main, "get_api_key", lambda: "test-token")

    def test_single_page_shorter_than_limit(self, monkeypatch):
        boards = [{"id": "b1"}, {"id": "b2"}]
        session = MagicMock()
        session.get.return_value = _make_response({"data": boards})
        monkeypatch.setattr(main.requests, "Session", lambda: session)

        result = main.fetch_boards()

        assert result == boards
        session.get.assert_called_once()
        _, kwargs = session.get.call_args
        assert kwargs["headers"] == {"Authorization": "Bearer test-token"}

    def test_paginates_until_partial_page(self, monkeypatch):
        first = [{"id": f"b{i}"} for i in range(50)]
        second = [{"id": "b50"}]
        session = MagicMock()
        session.get.side_effect = [
            _make_response({"data": first}),
            _make_response({"data": second}),
        ]
        monkeypatch.setattr(main.requests, "Session", lambda: session)

        result = main.fetch_boards()

        assert len(result) == 51
        assert result == first + second
        assert session.get.call_count == 2
        urls = [call.args[0] for call in session.get.call_args_list]
        assert "offset=0" in urls[0]
        assert "offset=50" in urls[1]

    def test_stops_on_empty_data(self, monkeypatch):
        session = MagicMock()
        session.get.return_value = _make_response({})
        monkeypatch.setattr(main.requests, "Session", lambda: session)

        result = main.fetch_boards()

        assert result == []
        session.get.assert_called_once()

    def test_returns_empty_list_on_request_exception(self, monkeypatch):
        session = MagicMock()
        session.get.side_effect = requests.RequestException("boom")
        monkeypatch.setattr(main.requests, "Session", lambda: session)

        result = main.fetch_boards()

        assert result == []

    def test_returns_empty_list_on_http_error(self, monkeypatch):
        resp = MagicMock()
        resp.raise_for_status.side_effect = requests.HTTPError("401")
        session = MagicMock()
        session.get.return_value = resp
        monkeypatch.setattr(main.requests, "Session", lambda: session)

        result = main.fetch_boards()

        assert result == []


class TestWriteCsv:
    def _read_csv(self, path):
        with open(path, newline="") as f:
            return list(csv.DictReader(f))

    def test_writes_header_only_for_empty_boards(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        main.write_csv([])
        content = (tmp_path / "boards.csv").read_text()
        assert content.strip() == "id,name,team,author,viewLink,createdAt"

    def test_writes_full_board_row(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        boards = [
            {
                "id": "b1",
                "name": "Alpha",
                "team": {"name": "Engineering"},
                "owner": {"name": "Alice"},
                "viewLink": "https://miro.com/app/board/b1",
                "createdAt": "2024-01-15T10:30:00Z",
            }
        ]
        main.write_csv(boards)
        rows = self._read_csv(tmp_path / "boards.csv")
        assert rows == [
            {
                "id": "b1",
                "name": "Alpha",
                "team": "Engineering",
                "author": "Alice",
                "viewLink": "https://miro.com/app/board/b1",
                "createdAt": "2024-01-15T10:30:00Z",
            }
        ]

    def test_handles_missing_team_and_owner(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        boards = [{"id": "b2", "name": "Beta"}]
        main.write_csv(boards)
        rows = self._read_csv(tmp_path / "boards.csv")
        assert rows[0]["team"] == ""
        assert rows[0]["author"] == ""
        assert rows[0]["viewLink"] == ""
        assert rows[0]["createdAt"] == ""

    def test_handles_null_team_and_owner(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        boards = [{"id": "b3", "name": "Gamma", "team": None, "owner": None}]
        main.write_csv(boards)
        rows = self._read_csv(tmp_path / "boards.csv")
        assert rows[0]["team"] == ""
        assert rows[0]["author"] == ""

    def test_handles_missing_id_and_name(self, tmp_path, monkeypatch):
        monkeypatch.chdir(tmp_path)
        main.write_csv([{}])
        rows = self._read_csv(tmp_path / "boards.csv")
        assert rows[0]["id"] == ""
        assert rows[0]["name"] == ""


class TestMain:
    def test_fetches_and_writes(self, monkeypatch, capsys):
        boards = [{"id": "b1"}, {"id": "b2"}]
        monkeypatch.setattr(main, "fetch_boards", lambda: boards)
        written = {}
        monkeypatch.setattr(main, "write_csv", lambda b: written.update(boards=b))

        main.main()

        assert written["boards"] == boards
        assert "2 Boards exportiert" in capsys.readouterr().out
