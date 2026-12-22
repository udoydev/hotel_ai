"""AI-002: knowledge-based room recommender (weighted scoring).

This is NOT a trained ML model. It is a transparent rule-based scorer; the weights are
design assumptions, not tuned values. Only rooms that are verified available for the
requested dates are ever scored."""
from collections import Counter

from reservations.models import Reservation
from reservations.services import available_rooms

WEIGHTS = {"budget": 0.35, "room_type": 0.25, "facilities": 0.20, "capacity": 0.10, "preference": 0.10}


def _budget_score(price, budget):
    if budget is None:
        return 1.0
    price, budget = float(price), float(budget)
    if budget <= 0:
        return 1.0 if price <= 0 else 0.0
    if price <= budget:
        return 1.0
    return max(0.0, 1.0 - (price - budget) / budget)


def _type_score(category_name, wanted):
    if not wanted or not isinstance(wanted, str):
        return 1.0
    return 1.0 if category_name.lower() == wanted.strip().lower() else 0.0


def _facility_score(have, wanted):
    wanted = [w.strip().lower() for w in (wanted or []) if isinstance(w, str) and w.strip()]
    if not wanted:
        return 1.0
    have = {h.lower() for h in (have or []) if isinstance(h, str)}
    return sum(1 for w in wanted if w in have) / len(wanted)


def _capacity_score(capacity, guests):
    # A room that fits exactly is best; very oversized rooms score lower.
    return max(0.4, 1.0 - 0.15 * max(capacity - guests, 0))


def preferred_category(user):
    """Most frequently booked category, or the category saved in the profile. None if unknown."""
    if user is None or not user.is_authenticated:
        return None
    prefs = user.preferences if isinstance(user.preferences, dict) else {}
    saved = prefs.get("room_type")
    if isinstance(saved, str) and saved.strip():
        return saved.strip()
    names = list(Reservation.objects.filter(user=user)
                 .exclude(status=Reservation.Status.CANCELLED)
                 .values_list("room__category__name", flat=True))
    return Counter(names).most_common(1)[0][0] if names else None


def _preference_score(category_name, preferred):
    if not preferred:
        return 0.5  # unknown preference: neutral, does not favour any room
    return 1.0 if category_name.lower() == preferred.lower() else 0.0


def recommend(*, check_in, check_out, guests=1, budget=None, room_type=None,
              facilities=None, user=None, limit=5):
    preferred = preferred_category(user)
    best_per_category = {}
    counts = Counter()
    for room in available_rooms(check_in, check_out, guests=guests):
        cat = room.category
        counts[cat.id] += 1
        parts = {
            "budget": _budget_score(cat.base_price, budget),
            "room_type": _type_score(cat.name, room_type),
            "facilities": _facility_score(cat.facilities, facilities),
            "capacity": _capacity_score(cat.capacity, guests),
            "preference": _preference_score(cat.name, preferred),
        }
        score = sum(WEIGHTS[k] * v for k, v in parts.items())
        if cat.id not in best_per_category:  # rooms in one category are identical for scoring
            best_per_category[cat.id] = (score, room, parts)

    results = []
    for score, room, parts in best_per_category.values():
        cat = room.category
        reasons = []
        if budget is not None:
            reasons.append("within budget" if float(cat.base_price) <= float(budget) else "above your budget")
        if room_type:
            reasons.append("matches requested room type" if parts["room_type"] == 1.0 else "different room type")
        if facilities:
            clean_fac = [f for f in facilities if isinstance(f, str) and f.strip()]
            have_lower = {x.lower() for x in (cat.facilities or []) if isinstance(x, str)}
            missing = [f for f in clean_fac if f.strip().lower() not in have_lower]
            if clean_fac:
                reasons.append("has all requested facilities" if not missing else "missing: " + ", ".join(missing))
        if preferred and parts["preference"] == 1.0:
            reasons.append("matches your booking history/profile")
        results.append({
            "room_id": room.id, "room_number": room.number, "category": cat.name,
            "price_per_night": str(cat.base_price), "capacity": cat.capacity,
            "facilities": cat.facilities, "rooms_available_in_category": counts[cat.id],
            "score": round(score * 100, 1), "reasons": reasons,
            "breakdown": {k: round(v, 2) for k, v in parts.items()},
            "availability_verified": True,
        })
    results.sort(key=lambda r: (-r["score"], float(r["price_per_night"])))
    return results[:limit]
