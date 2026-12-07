from .models import Listing


class Filters:
    def __init__(self, cfg: dict):
        self.c = cfg or {}

    def matches(self, l: Listing) -> tuple[bool, str]:
        c = self.c
        strict = c.get("strict_unknown", False)

        def num_check(val, lo, hi, name):
            if val is None:
                return (not strict, f"{name} unknown")
            if lo is not None and val < lo:
                return False, f"{name} < {lo}"
            if hi is not None and val > hi:
                return False, f"{name} > {hi}"
            return True, ""

        ok, why = num_check(l.price, c.get("price_min"), c.get("price_max"), "price")
        if not ok:
            return False, why
        ok, why = num_check(l.area, c.get("area_min"), c.get("area_max"), "area")
        if not ok:
            return False, why

        rooms = c.get("rooms")
        if rooms:
            if l.rooms is None:
                if strict:
                    return False, "rooms unknown"
            elif l.rooms not in rooms:
                return False, f"rooms {l.rooms} not in {rooms}"

        text = l.text
        inc = [d.lower() for d in c.get("districts_include") or []]
        if inc and not any(d in text for d in inc):
            return False, "district not included"
        if any(d.lower() in text for d in c.get("districts_exclude") or []):
            return False, "district excluded"
        kw_inc = [k.lower() for k in c.get("keywords_include") or []]
        if kw_inc and not any(k in text for k in kw_inc):
            return False, "no include keyword"
        if any(k.lower() in text for k in c.get("keywords_exclude") or []):
            return False, "exclude keyword"

        if c.get("long_term_only", True):
            if l.long_term is False or (l.long_term is None and strict):
                return False, "not long-term"
        return True, "ok"
