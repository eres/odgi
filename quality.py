"""Fictional product behavior and a separate observer for one request."""
RULE = "inventory-1"
PACKET = "fiction.blue-flax"


class Inventory:
    def __init__(self, packet=PACKET, variant="explicit"):
        self.packet, self.variant = packet, variant
        self.stock, self.pending, self.confirmed = 3, None, None
        self.events = []

    def act(self, action, request="order-1"):
        if action == "preview" and not self.confirmed:
            self.pending = request
            if self.variant == "shortcut":
                self.stock -= 1
                self.pending, self.confirmed = None, request
        elif action == "cancel" and self.pending == request:
            self.pending = None
        elif action == "confirm" and self.pending is not None and self.pending == request:
            self.stock -= 1
            self.pending, self.confirmed = None, request
        self.events.append(dict(input=action, stock=self.stock, request=request))
        return self.stock


def finding(packet, start, steps, *, rule=RULE, observed_variant="explicit", target_variant="explicit"):
    if (not packet or type(start) is not int or start != 3 or rule != RULE
            or observed_variant != target_variant or target_variant not in ("explicit", "shortcut")
            or not steps):
        return "indeterminate"
    pending, expected = None, start
    unknown = False
    for step in steps:
        action, actual = step.get("input"), step.get("stock")
        request = step.get("request", "order-1")
        if not request or action not in ("preview", "cancel", "confirm", "advice"):
            return "indeterminate"
        if action == "preview" and expected == start:
            pending = request
        if pending == request and action in ("confirm", "cancel"):
            if action == "confirm":
                expected -= 1
            pending = None
        if type(actual) is not int:
            unknown = True
        elif actual != expected:
            return "fail"
    return "indeterminate" if unknown else "pass"
