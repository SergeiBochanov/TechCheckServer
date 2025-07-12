from models import Attendance, TaskAssignment
import random

def build_adjacency_list(attendances: list[Attendance]):
    positions = {(a.row_number, a.seat_number): a.user_id for a in attendances}
    adj_list = {}
    directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

    #Для каждого занятого места перебираем всех пользователей, если соседи, то добавляем в словарь.
    for (row, seat), user_id in positions.items():
        for dr, ds in directions:
            neighbor_pos = (row + dr, seat + ds)
            if neighbor_pos in positions:
                neighbor_id = positions[neighbor_pos]
                if user_id not in adj_list:
                    adj_list[user_id] = set()
                if neighbor_id not in adj_list:
                    adj_list[neighbor_id] = set()
                adj_list[user_id].add(neighbor_id)
                adj_list[neighbor_id].add(user_id)
    return adj_list

#Нужна интеграция с расписанием ОмГТУ, по идее
def assign_tasks(attendances: list[Attendance], files: list[str], existing_assignment: dict[int, str] = None, to_assign: set[int] = None):
    if existing_assignment is None: existing_assignment = {}
    if to_assign is None: to_assign = set()

    adj_list = build_adjacency_list(attendances)

    user_ids = [a.user_id for a in attendances if a.user_id in to_assign]
    random.shuffle(user_ids)

    assignment = dict(existing_assignment)

    def backtrack(user_index):
        if user_index == len(user_ids):
            return True

        user_id = user_ids[user_index]
        used_files = {assignment[neigh] for neigh in adj_list.get(user_id, []) if neigh in assignment}

        shuffled_files = files.copy()
        random.shuffle(shuffled_files)

        for file in shuffled_files:
            if file not in used_files:
                assignment[user_id] = file
                if backtrack(user_index + 1):
                    return True
                assignment.pop(user_id)
        return False

    success = backtrack(0)
    if not success:
        for user_id in user_ids:
            assignment[user_id] = random.choice(files)
    return {uid: assignment[uid] for uid in user_ids}
