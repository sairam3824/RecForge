from __future__ import annotations


def build_explanation(
    title: str,
    genres: list[str],
    reason_codes: list[str],
    favorite_genres: list[str],
    llm_hint: str | None = None,
) -> str:
    genre_overlap = [genre for genre in genres if genre in favorite_genres]
    if "similar_item" in reason_codes and genre_overlap:
        return f"Because you tend to enjoy {' / '.join(genre_overlap[:2])} stories like {title}."
    if "cf_signal" in reason_codes:
        return "Popular with people who rate similarly to you."
    if "preferred_genre" in reason_codes and genre_overlap:
        return f"Matches your interest in {' / '.join(genre_overlap[:2])}."
    if "trending" in reason_codes:
        return "Trending now with strong recent engagement."
    if llm_hint:
        return llm_hint
    return "Picked from a blend of your activity, metadata similarity, and overall momentum."

