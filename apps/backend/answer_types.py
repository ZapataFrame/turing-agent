"""Private answer metadata; public JSON contracts remain unchanged."""


class Answer(tuple):
    def __new__(cls, status, text, citations, *, kind="standard"):
        value = super().__new__(cls, (status, text, citations))
        value.kind = kind
        return value


class QueryResult(dict):
    def __init__(self, *args, kind="standard", **kwargs):
        super().__init__(*args, **kwargs)
        self.kind = kind
