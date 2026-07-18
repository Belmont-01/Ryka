from connectors import gdrive


def test_extract_file_id_from_drive_url():
    url = "https://drive.google.com/file/d/1AbCdEfGh12345/view?usp=sharing"
    assert gdrive.extract_file_id(url) == "1AbCdEfGh12345"


def test_extract_file_id_from_sheets_url():
    url = "https://docs.google.com/spreadsheets/d/1XyZ999/edit#gid=0"
    assert gdrive.extract_file_id(url) == "1XyZ999"


def test_extract_file_id_passthrough():
    assert gdrive.extract_file_id("bareid123") == "bareid123"
