class HistoryDB:
    def __init__(self, dsn: str):
        self.dsn = dsn

    def append(self, session_id: str, message: dict) -> None:
        return None
