class AMapClient:
    def __init__(self, api_key: str):
        self.api_key = api_key

    def geocode(self, address: str) -> dict:
        return {"address": address, "location": None}
