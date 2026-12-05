import pandas as pd
import pytest
import requests
from bs4 import BeautifulSoup

from src import wikipedia_scraper as scraper


def make_governorates_table():
    html = """
    <table class="wikitable">
      <tr><th colspan="8">Governorates</th></tr>
      <tr>
        <th rowspan="2">Name</th>
        <th colspan="2">Area</th>
        <th rowspan="2">Population (Nov. 2023 estimate)</th>
        <th colspan="2">Density (Nov. 2023)</th>
        <th rowspan="2">Capital</th>
        <th rowspan="2">Economic Region</th>
      </tr>
      <tr>
        <th>km 2</th><th>sq mi</th>
        <th>per km 2</th><th>per sq mi</th>
      </tr>
      <tr>
        <td>Alexandria</td><td>2,300</td><td>890</td>
        <td>5,703,824</td><td>2,480</td><td>6,400</td>
        <td>Alexandria</td><td>Alexandria</td>
      </tr>
      <tr>
        <td>Cairo</td><td>3,085</td><td>1,191</td>
        <td>10,456,284</td><td>3,389</td><td>8,778</td>
        <td>Cairo</td><td>Greater Cairo</td>
      </tr>
    </table>
    """
    return BeautifulSoup(html, "html.parser").find("table")


def make_wikipedia_page():
    return (
        '<html><body><span id="List_of_governorates"></span>'
        f"{make_governorates_table()}"
        "</body></html>"
    )


class FakeResponse:
    def __init__(self, text, status_code=200):
        self.text = text
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"HTTP {self.status_code}")


def test_clean_footnotes_removes_reference_markers():
    assert scraper.clean_footnotes("Cairo [1]") == "Cairo"
    assert scraper.clean_footnotes("Alexandria [ 25 ]") == "Alexandria"


def test_get_header_indexes_handles_rowspan_and_colspan():
    indexes = scraper.get_header_indexes(make_governorates_table())

    assert indexes is not None
    assert indexes["name"] == 0
    assert indexes["population"] == 3
    assert indexes["data_start_row"] == 3


def test_extract_governorates_uses_population_column_not_area_or_density():
    result = scraper.extract_governorates(make_governorates_table())

    assert result.to_dict("records") == [
        {"governorate": "Alexandria", "population": 5_703_824},
        {"governorate": "Cairo", "population": 10_456_284},
    ]


def test_find_governorates_table_rejects_missing_section():
    with pytest.raises(ValueError, match="section was not found"):
        scraper.find_governorates_table("<html><body><table></table></body></html>")


def test_validate_governorates_accepts_27_valid_rows():
    df = pd.DataFrame({
        "governorate": [f"Governorate {i}" for i in range(27)],
        "population": [100_000 + i for i in range(27)],
    })

    # The function validates shape and basic quality, not external population accuracy.
    scraper.validate_governorates(df)


@pytest.mark.parametrize(
    "df",
    [
        pd.DataFrame(columns=["governorate", "population"]),
        pd.DataFrame({
            "governorate": ["Cairo", "Cairo"],
            "population": [1_000_000, 2_000_000],
        }),
        pd.DataFrame({
            "governorate": ["Cairo"] * 27,
            "population": [1_000_000] * 27,
        }),
        pd.DataFrame({
            "governorate": ["Cairo"] * 26 + ["Giza"],
            "population": [1_000_000] * 26 + [-1],
        }),
    ],
)
def test_validate_governorates_rejects_invalid_data(df):
    with pytest.raises(ValueError):
        scraper.validate_governorates(df)


def test_download_reuses_valid_cache_without_network(tmp_path, monkeypatch):
    cached_page = make_wikipedia_page()
    cache_file = tmp_path / "wikipedia_governorates.html"
    cache_file.write_text(cached_page, encoding="utf-8")
    monkeypatch.setattr(scraper, "CACHE_FILE", cache_file)
    monkeypatch.setattr(scraper, "RAW_DIR", tmp_path)
    monkeypatch.setattr(
        scraper.requests,
        "get",
        lambda *args, **kwargs: pytest.fail("cache hit must not access network"),
    )

    assert scraper.download_wikipedia_page() == cached_page


def test_download_checks_robots_paces_requests_and_records_snapshot(
    tmp_path, monkeypatch
):
    page = make_wikipedia_page()
    responses = [
        FakeResponse("User-agent: *\nAllow: /\n"),
        FakeResponse(page),
    ]
    requests_seen = []
    sleeps = []
    monotonic_values = iter([0.0, 0.2, 1.2])
    monkeypatch.setattr(scraper, "CACHE_FILE", tmp_path / "wikipedia_governorates.html")
    monkeypatch.setattr(scraper, "RAW_DIR", tmp_path)
    monkeypatch.setattr(scraper, "_last_request_monotonic", None)
    monkeypatch.setattr(scraper.time, "monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr(scraper.time, "sleep", sleeps.append)

    def fake_get(url, headers, timeout):
        requests_seen.append((url, headers, timeout))
        return responses.pop(0)

    monkeypatch.setattr(scraper.requests, "get", fake_get)

    result = scraper.download_wikipedia_page()

    assert result == page
    assert [request[0] for request in requests_seen] == [
        scraper.ROBOTS_URL,
        scraper.WIKIPEDIA_URL,
    ]
    user_agent = requests_seen[0][1]["User-Agent"]
    assert user_agent.startswith("EgyptianFoodPriceMonitorBot/")
    assert user_agent.endswith("Python-requests")
    assert requests_seen[1][1]["User-Agent"] == user_agent
    assert len(sleeps) == 1 and sleeps[0] >= 0.8

    snapshots = list(tmp_path.glob("wikipedia_governorates_*.html"))
    assert len(snapshots) == 1
    manifest = pd.read_csv(tmp_path / "MANIFEST.csv", encoding="utf-8-sig")
    row = manifest.loc[manifest["file"].eq(snapshots[0].name)].iloc[0]
    assert row["retrieval_time_status"] == "recorded_at_fetch"
    assert row["rows"] == 2
    assert str(row["retrieved_at_utc"]).endswith("+00:00")


def test_disallowed_robots_rule_prevents_page_request(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(scraper, "CACHE_FILE", tmp_path / "wikipedia_governorates.html")
    monkeypatch.setattr(scraper, "RAW_DIR", tmp_path)
    monkeypatch.setattr(scraper, "_last_request_monotonic", None)
    monkeypatch.setattr(scraper.time, "sleep", lambda _seconds: None)
    monkeypatch.setattr(scraper.time, "monotonic", lambda: 10.0)

    def fake_get(url, headers, timeout):
        calls.append(url)
        return FakeResponse(
            "User-agent: *\nDisallow: /wiki/Subdivisions_of_Egypt\n"
        )

    monkeypatch.setattr(scraper.requests, "get", fake_get)

    with pytest.raises(RuntimeError, match="robots.txt disallows"):
        scraper.download_wikipedia_page()

    assert calls == [scraper.ROBOTS_URL]
    assert not list(tmp_path.glob("wikipedia_governorates_*.html"))


def test_robots_http_error_fails_closed(tmp_path, monkeypatch):
    monkeypatch.setattr(scraper, "CACHE_FILE", tmp_path / "wikipedia_governorates.html")
    monkeypatch.setattr(scraper, "RAW_DIR", tmp_path)
    monkeypatch.setattr(scraper, "_last_request_monotonic", None)
    monkeypatch.setattr(scraper.time, "monotonic", lambda: 1.0)
    monkeypatch.setattr(scraper.time, "sleep", lambda _seconds: None)
    calls = []

    def fake_get(url, headers, timeout):
        calls.append(url)
        return FakeResponse("", status_code=403)

    monkeypatch.setattr(scraper.requests, "get", fake_get)

    with pytest.raises(RuntimeError, match="Could not verify Wikipedia robots.txt"):
        scraper.download_wikipedia_page()

    assert calls == [scraper.ROBOTS_URL]
