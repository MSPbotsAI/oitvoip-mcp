from .._json import error_envelope

NO_TOKEN = error_envelope(
    "not_configured",
    "No Oitvoip credentials. Send the X-Oitvoip-Site, X-Oitvoip-Client-Id, "
    "X-Oitvoip-Client-Secret, X-Oitvoip-Username, and X-Oitvoip-Password headers.",
    False,
)
