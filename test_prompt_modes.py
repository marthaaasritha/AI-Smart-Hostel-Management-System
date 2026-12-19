"""Checks that educational prompt modes differ without changing facts."""
from hostel_copilot import respond
from test_hostel_copilot import data


def test_three_modes_show_distinct_room_outputs():
    answers = {mode: respond('Recommend a room', *data(), mode=mode)[0]
               for mode in ('Zero-shot', 'Few-shot', 'Prompt chaining')}
    assert len(set(answers.values())) == 3
    assert all('A-01' in message for message in answers.values())
    assert '**Available Beds:** 1' in answers['Few-shot']
    assert '**Step 3 · Evaluate:**' in answers['Prompt chaining']
    assert '**Step 3 · Evaluate:**' not in answers['Zero-shot']


def test_three_modes_consistent_student_counts():
    answers = {mode: respond('How many students need rooms?', *data(), mode=mode)[0]
               for mode in ('Zero-shot', 'Few-shot', 'Prompt chaining')}
    assert all('2' in a and '1' in a for a in answers.values())
    assert 'Waiting for Room' in answers['Few-shot']
    assert 'Step 2 · Retrieve' in answers['Prompt chaining']
