"""Optional read-only Redfish interlock. Requires independent restart inhibition."""

import http.client
import json
import re
import ssl
import uuid
from pathlib import Path

from experiments.fenced_point import require


class Power:
    def __init__(self, config):
        path = Path(config)
        require(
            path.stat().st_mode & 0o077 == 0, "protect BMC configuration with chmod 600"
        )
        data = json.loads(path.read_text())
        self.host = data["host"]
        self.system = data["system"]
        require(
            re.fullmatch(r"[A-Za-z0-9.-]+", self.host)
            and re.fullmatch(r"[A-Za-z0-9_.-]+", self.system)
            and self.system not in (".", ".."),
            "invalid BMC address",
        )
        self.context = ssl.create_default_context(cafile=data.get("ca_file"))
        self.token = data["token"]
        require(
            self.token and self.token.isascii() and self.token.isprintable(),
            "invalid session token",
        )
        identity = uuid.UUID(data["uuid"])
        require(0 < identity.int < (1 << 128) - 1, "invalid hardware UUID")
        self.binding = {
            "host": self.host,
            "system": self.system,
            "uuid": str(identity),
            "worker": data["worker"],
        }

    def read(self):
        c = http.client.HTTPSConnection(self.host, timeout=4, context=self.context)
        try:
            c.request(
                "GET",
                "/redfish/v1/Systems/" + self.system,
                headers={"X-Auth-Token": self.token, "Cache-Control": "no-cache"},
            )
            response = c.getresponse()
            require(response.status == 200, "BMC unavailable")
            body = response.read(1048577)
            require(len(body) <= 1048576, "invalid BMC response")
            return json.loads(body)
        finally:
            c.close()

    def check(self, plan, expected):
        require(
            plan["origin"] == self.binding["worker"]
            and plan["target"]
            and plan["origin"] != plan["target"]
            and plan["power"] == self.binding,
            "wrong hardware binding",
        )
        r = self.read()
        require(
            r["Id"] == self.system
            and str(uuid.UUID(r["UUID"])) == self.binding["uuid"],
            "wrong physical system",
        )
        require(
            r["PowerRestorePolicy"] == "AlwaysOff" and r["PowerState"] == expected,
            "power condition not satisfied",
        )
