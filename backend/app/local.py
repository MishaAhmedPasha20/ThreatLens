"""Guard the single local ASGI listener before body parsing."""

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

HOST = b"127.0.0.1:8000"
MAX_BODY = 4096


class LocalOnly:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        def values(key: bytes) -> list[bytes]:
            return [v for k, v in scope["headers"] if k.lower() == key]

        async def reject(status: int) -> None:
            await JSONResponse({"detail": "Request rejected"}, status)(
                scope, receive, send
            )

        if (
            not scope.get("client")
            or scope["client"][0] != "127.0.0.1"
            or values(b"host") != [HOST]
            or values(b"origin") not in ([], [b"http://" + HOST])
            or len(scope["query_string"]) > 1024
        ):
            await reject(403)
            return
        if scope["method"] == "POST" and values(b"content-type") not in (
            [b"application/json"],
            [b"application/json; charset=utf-8"],
        ):
            await reject(415)
            return
        size = values(b"content-length")
        if size and (
            len(size) != 1
            or not size[0].isdigit()
            or len(size[0]) > 6
            or int(size[0]) > MAX_BODY
        ):
            await reject(413)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_BODY:
                await reject(413)
                return
            body.extend(chunk)
            if not message.get("more_body"):
                break
        if scope["method"] == "POST" and (
            not body or body.count(b"[") + body.count(b"{") > 16
        ):
            await reject(422)
            return
        pending = True

        async def replay():
            nonlocal pending
            if pending:
                pending = False
                return {"type": "http.request", "body": bytes(body), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
