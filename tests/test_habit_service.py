from datetime import date, timedelta

from app.services.habit_service import (
    compute_longest_streak,
    compute_streak,
    count_completions_in_week,
    is_at_risk,
    start_of_week,
)


def test_streak_zero_when_no_completions():
    assert compute_streak([], date(2026, 1, 10)) == 0


def test_streak_counts_consecutive_days_including_today():
    today = date(2026, 1, 10)
    days = [today, today - timedelta(days=1), today - timedelta(days=2)]
    assert compute_streak(days, today) == 3


def test_streak_still_counts_if_yesterday_done_but_not_today_yet():
    today = date(2026, 1, 10)
    days = [today - timedelta(days=1), today - timedelta(days=2)]
    assert compute_streak(days, today) == 2


def test_streak_breaks_on_gap():
    today = date(2026, 1, 10)
    days = [today, today - timedelta(days=3)]
    assert compute_streak(days, today) == 1


def test_streak_zero_if_last_completion_older_than_yesterday():
    today = date(2026, 1, 10)
    days = [today - timedelta(days=2)]
    assert compute_streak(days, today) == 0


def test_skipped_day_pauses_the_streak_without_breaking_it():
    today = date(2026, 1, 10)
    days = [today, today - timedelta(days=2)]
    skipped = [today - timedelta(days=1)]
    assert compute_streak(days, today, skipped) == 2


def test_skipped_day_does_not_itself_add_to_the_streak():
    today = date(2026, 1, 10)
    days = [today - timedelta(days=1)]
    skipped = [today]
    assert compute_streak(days, today, skipped) == 1


def test_a_gap_still_breaks_the_streak_even_with_skips_elsewhere():
    today = date(2026, 1, 10)
    days = [today, today - timedelta(days=3)]
    skipped = [today - timedelta(days=5)]
    assert compute_streak(days, today, skipped) == 1


def test_only_skips_with_no_completions_ever_is_zero_streak():
    today = date(2026, 1, 10)
    assert compute_streak([], today, [today, today - timedelta(days=1)]) == 0


def test_start_of_week_returns_monday():
    assert start_of_week(date(2026, 1, 10)) == date(2026, 1, 5)


def test_start_of_week_is_idempotent_on_monday():
    monday = date(2026, 1, 5)
    assert start_of_week(monday) == monday


def test_count_completions_in_week_only_counts_current_week():
    today = date(2026, 1, 10)
    days = [
        date(2026, 1, 5),
        date(2026, 1, 7),
        today,
        date(2026, 1, 4),
    ]
    assert count_completions_in_week(days, today) == 3


def test_count_completions_in_week_zero_when_no_completions_this_week():
    assert count_completions_in_week([date(2026, 1, 1)], date(2026, 1, 10)) == 0


def test_never_at_risk_once_completed_today():
    today = date(2026, 1, 10)
    assert is_at_risk(7, 0, True, today) is False


def test_not_at_risk_once_the_weekly_target_is_already_met():
    today = date(2026, 1, 10)
    assert is_at_risk(3, 3, False, today) is False


def test_at_risk_when_every_remaining_day_is_needed():
    today = date(2026, 1, 10)
    assert is_at_risk(7, 5, False, today) is True


def test_not_at_risk_with_slack_left_in_the_week():
    today = date(2026, 1, 10)
    assert is_at_risk(7, 6, False, today) is False


def test_not_at_risk_early_in_the_week_even_if_behind():
    today = date(2026, 1, 5)
    assert is_at_risk(3, 0, False, today) is False


def test_longest_streak_zero_when_no_completions():
    assert compute_longest_streak([]) == 0


def test_longest_streak_counts_consecutive_days():
    start = date(2026, 1, 1)
    days = [start + timedelta(days=offset) for offset in range(4)]
    assert compute_longest_streak(days) == 4


def test_longest_streak_keeps_an_older_run_that_beat_the_current_one():
    start = date(2026, 1, 1)
    older_run = [start + timedelta(days=offset) for offset in range(5)]
    current_run = [start + timedelta(days=20), start + timedelta(days=21)]
    assert compute_longest_streak(older_run + current_run) == 5


def test_longest_streak_breaks_on_a_gap():
    start = date(2026, 1, 1)
    days = [start, start + timedelta(days=2)]
    assert compute_longest_streak(days) == 1


def test_longest_streak_bridges_a_frozen_day_without_counting_it():
    start = date(2026, 1, 1)
    days = [start, start + timedelta(days=2)]
    skipped = [start + timedelta(days=1)]
    assert compute_longest_streak(days, skipped) == 2


def test_longest_streak_is_zero_with_only_frozen_days():
    assert compute_longest_streak([], [date(2026, 1, 1), date(2026, 1, 2)]) == 0


def test_longest_streak_is_never_below_the_current_streak():
    today = date(2026, 1, 10)
    days = [today, today - timedelta(days=1), today - timedelta(days=3)]
    skipped = [today - timedelta(days=2)]
    assert compute_longest_streak(days, skipped) >= compute_streak(days, today, skipped)
