from fastapi import HTTPException


class ScrapeError(Exception):
    def __init__(self, message: str, url: str = ""):
        self.message = message
        self.url = url
        super().__init__(message)


class RewriteError(Exception):
    def __init__(self, message: str):
        self.message = message
        super().__init__(message)


class PublishError(Exception):
    def __init__(self, message: str, platform: str = ""):
        self.message = message
        self.platform = platform
        super().__init__(message)


class NotFoundError(HTTPException):
    def __init__(self, resource: str, id: int):
        super().__init__(status_code=404, detail=f"{resource} with id={id} not found")
