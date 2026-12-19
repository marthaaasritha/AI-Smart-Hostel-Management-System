"""Explainable, deterministic decision support for a fictional university hostel demo.

These methods are heuristics, not trained AI or verified risk predictions.
"""
import pandas as pd


def occupancy_summary(rooms):
    if rooms.empty:
        return {'capacity': 0, 'occupied': 0, 'available': 0, 'rate': 0.0}
    capacity = int(rooms['capacity'].sum())
    occupied = int(rooms['occupied'].sum())
    return {'capacity': capacity, 'occupied': occupied, 'available': capacity - occupied,
            'rate': 100 * occupied / capacity if capacity else 0.0}


def block_health(rooms):
    """Return block-wise utilization; maintenance beds are flagged, not silently excluded."""
    columns = ['block', 'rooms', 'capacity', 'occupied', 'available', 'maintenance_rooms', 'utilization', 'status']
    if rooms.empty:
        return pd.DataFrame(columns=columns)
    records = []
    for block, group in rooms.groupby('block', sort=True):
        cap = int(group['capacity'].sum())
        occ = int(group['occupied'].sum())
        util = round(100 * occ / cap, 1) if cap else 0.0
        maintenance = int(group['maintenance'].sum())
        status = 'High occupancy' if util >= 85 else 'Low occupancy' if util < 35 else 'Balanced'
        records.append({'block': block, 'rooms': len(group), 'capacity': cap, 'occupied': occ,
                        'available': cap-occ, 'maintenance_rooms': maintenance,
                        'utilization': util, 'status': status})
    return pd.DataFrame(records, columns=columns)


def maintenance_score(category, description, status='Pending'):
    """Explainable triage; does not replace a trained professional's safety assessment."""
    description = str(description or '').lower()
    base = {'Electrical': 55, 'Water Supply': 55, 'Plumbing': 35, 'Internet': 25,
            'Furniture': 15, 'Housekeeping': 15}.get(str(category), 20)
    matched = []
    terms = {'fire': 35, 'sparking': 35, 'smoke': 35, 'shock': 35,
             'flood': 25, 'leak': 15, 'no water': 25, 'unsafe': 25,
             'broken': 10, 'urgent': 10, 'not working': 5}
    for term, bonus in terms.items():
        if term in description:
            base += bonus
            matched.append(term)
    if status == 'In Progress':
        base -= 5
    score = max(0, min(100, base))
    priority = 'Critical' if score >= 85 else 'High' if score >= 55 else 'Medium' if score >= 30 else 'Low'
    return {'score': score, 'priority': priority,
            'reason': f"Category: {category}; keyword signals: {', '.join(matched) if matched else 'none'}"}


def smart_alerts(rooms, students, complaints):
    """Return prioritized, human-reviewable actions based on current records."""
    alerts = []
    summary = occupancy_summary(rooms)
    if summary['rate'] >= 85:
        alerts.append({'severity': 'High', 'area': 'Capacity', 'title': 'Hostel nearing capacity',
                       'detail': f"{summary['rate']:.1f}% beds occupied; review remaining allocations.", 'action': 'Review Rooms & Allocation'})
    if not rooms.empty:
        maintenance = rooms[rooms['maintenance'] == 1]
        if not maintenance.empty:
            affected = maintenance[maintenance['occupied'] > 0]
            if not affected.empty:
                alerts.append({'severity': 'High', 'area': 'Safety review', 'title': 'Occupied room under maintenance',
                               'detail': f"{len(affected)} maintenance room(s) still have allocated students.", 'action': 'Review relocation manually'})
            alerts.append({'severity': 'Medium', 'area': 'Maintenance', 'title': 'Rooms unavailable for allocation',
                           'detail': f"{len(maintenance)} room(s) marked under maintenance.", 'action': 'Review Rooms & Allocation'})
        for _, row in block_health(rooms).iterrows():
            if row['utilization'] >= 85:
                alerts.append({'severity': 'Medium', 'area': 'Occupancy', 'title': f"Block {row['block']} is heavily occupied",
                               'detail': f"{row['utilization']:.1f}% utilization in this block.", 'action': 'Check spare beds in other blocks'})
    if not students.empty:
        unassigned = int(students['room_id'].isna().sum())
        if unassigned:
            alerts.append({'severity': 'Medium', 'area': 'Allocation', 'title': 'Students without assigned rooms',
                           'detail': f'{unassigned} student(s) need allocation.', 'action': 'Open Rooms & Allocation'})
        fees = (students['fee_due'] - students['fee_paid']).clip(lower=0)
        if float(fees.sum()) > 0:
            alerts.append({'severity': 'Medium', 'area': 'Fees', 'title': 'Outstanding demo fee balances',
                           'detail': f"₹{fees.sum():,.0f} outstanding across {int((fees > 0).sum())} student(s).", 'action': 'Review Fee Management'})
    if not complaints.empty:
        opened = complaints[complaints['status'].isin(['Pending', 'In Progress'])]
        for _, complaint in opened.iterrows():
            score = maintenance_score(complaint['category'], complaint['description'], complaint['status'])
            if score['priority'] in ('High', 'Critical'):
                alerts.append({'severity': 'High' if score['priority'] == 'Critical' else 'Medium',
                               'area': 'Complaint', 'title': f"Review complaint #{complaint['id']}: {score['priority']}",
                               'detail': score['reason'], 'action': 'Open Complaints for human review'})
    if not alerts:
        alerts.append({'severity': 'Info', 'area': 'Operations', 'title': 'No rule-based alerts found',
                       'detail': 'Review records periodically; this is not a safety certification.', 'action': 'Continue monitoring'})
    order = {'High': 0, 'Medium': 1, 'Info': 2}
    return sorted(alerts, key=lambda x: order.get(x['severity'], 3))


def simulate_arrivals(rooms, incoming, planned_beds=0):
    """Hypothetical scenario; never modifies the underlying SQLite database."""
    total = occupancy_summary(rooms)
    incoming, planned_beds = max(0, int(incoming)), max(0, int(planned_beds))
    # Maintenance rooms cannot be used for new allocation, even if physically empty.
    usable = rooms[(rooms['maintenance'] == 0)] if not rooms.empty else rooms
    available_usable = int((usable['capacity'] - usable['occupied']).clip(lower=0).sum()) if not usable.empty else 0
    supply = available_usable + planned_beds
    shortage = max(0, incoming - supply)
    future_capacity = total['capacity'] + planned_beds
    anticipated_occupancy = total['occupied'] + min(incoming, supply)
    return {'incoming': incoming, 'allocatable_beds': supply, 'shortage': shortage,
            'rooms_needed_3_beds': (shortage + 2) // 3,
            'projected_rate': round(100 * anticipated_occupancy / future_capacity, 1) if future_capacity else 0.0,
            'note': 'Assumes all new beds are immediately available; does not model gender, preferences, or staffing.'}
