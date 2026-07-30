import httpx


class OitvoipError(Exception):
    def __init__(self, message: str):
        super().__init__(f"Oitvoip (NetSapiens) API error: {message}")


class OitvoipClient:
    """Async httpx client wrapping the NetSapiens ns-api (Oitvoip's hosted
    VoIP/UCaaS platform runs on NetSapiens).

    Auth is a standard OAuth2 "password" grant:

      POST https://{site}/ns-api/oauth2/token/
        grant_type=password&client_id=...&client_secret=...&username=...&password=...
      -> {"access_token": "...", "expires_in": 3600, "token_type": "Bearer", ...}

    The resulting access_token is valid for 1 hour, but this client
    re-authenticates fresh on every single call rather than caching it
    across MCP requests, to stay fully stateless.
    """

    def __init__(self, site: str, client_id: str, client_secret: str, username: str, password: str):
        self._site = site.rstrip("/")
        self._client_id = client_id
        self._client_secret = client_secret
        self._username = username
        self._password = password

    async def _login(self, client: httpx.AsyncClient) -> str:
        try:
            resp = await client.post(
                f"https://{self._site}/ns-api/oauth2/token/",
                data={
                    "grant_type": "password",
                    "client_id": self._client_id,
                    "client_secret": self._client_secret,
                    "username": self._username,
                    "password": self._password,
                },
            )
        except httpx.RequestError as e:
            raise OitvoipError(f"{e or type(e).__name__} (oauth2/token)") from e
        if resp.status_code >= 400:
            raise OitvoipError(f"HTTP {resp.status_code} during login: {resp.text}")
        access_token = resp.json().get("access_token")
        if not access_token:
            raise OitvoipError(f"login did not return an access_token: {resp.text}")
        return access_token

    def _clean(self, params: dict | None) -> dict:
        if not params:
            return {}
        return {k: v for k, v in params.items() if v is not None}

    async def call(
        self, method: str, object_name: str, action: str, query: dict | None = None, body: dict | None = None
    ) -> object:
        async with httpx.AsyncClient(timeout=30.0) as client:
            token = await self._login(client)
            headers = {"Authorization": f"Bearer {token}", "Accept": "application/json"}
            query_params = {"object": object_name, "action": action, **self._clean(query)}
            try:
                resp = await client.request(
                    method,
                    f"https://{self._site}/ns-api/",
                    headers=headers,
                    params=query_params,
                    data=self._clean(body),
                )
            except httpx.RequestError as e:
                raise OitvoipError(f"{e or type(e).__name__} (object={object_name})") from e
            if resp.status_code >= 400:
                raise OitvoipError(
                    f"HTTP {resp.status_code} calling object={object_name}: {resp.text} "
                    f"(warning header: {resp.headers.get('Warning', '')})"
                )
            return resp.json()
