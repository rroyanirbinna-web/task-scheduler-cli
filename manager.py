import bisect
import itertools
import json
import os
import uuid
from datetime import datetime, timedelta

from models import Task, Priority, Task_meta_data
from collections import deque
import copy


class TaskEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, Priority):
            return obj.name
        if isinstance(obj, set):
            return list(obj)
        if isinstance(obj, uuid.UUID):
            return str(obj)
        if isinstance(obj, Task):
            return {"task_id": obj.task_id,
                    "title": obj.title,
                    "description": obj.description,
                    "priority": obj.priority,
                    "deadline": obj.deadline,
                    "category": obj.category,
                    "is_completed": obj.is_completed,
                    "tags": getattr(obj, "tags", set())
                    }
        return super().default(obj)


class PriorityQueue:
    def __init__(self):
        self._queue = []

    def push(self, task):
        if not isinstance(task, Task):
            raise TypeError("Only Task objects can be added to the queue ")
        bisect.insort(self._queue, task)

    def pop_task(self):
        if not self._queue:
            raise IndexError("Cannot pop from empty queue")
        return self._queue.pop(0)

    def __len__(self):
        return len(self._queue)

    def __iter__(self):
        return iter(self._queue)

    def __getitem__(self, index):
        return self._queue[index]

    def __contains__(self, task):
        return task in self._queue

    def get_top_tasks(self, n):
        return self._queue[:n]


class NoMoreUndoError (Exception):
    pass


class Undoredomixin:
    def history(self, limit=10):
        self.undo_stack = deque(maxlen=limit)
        self.redo_stack = []

    def save_state(self, operation, task):
        task_snapshot = copy.deepcopy(task)
        self.undo_stack.append((operation, task.task_id, task_snapshot))
        self.redo_stack.clear()

    def execute_undo(self):
        if not self.undo_stack:
            raise NoMoreUndoError("No actions left to undo !")
        operation, task_id, previous_state = self.undo_stack.pop()

        return operation, previous_state


class TaskManager(Undoredomixin):
    def __init__(self):
        self.queue = PriorityQueue()
        self.tasks = {}
        self.dependencies = {}
        self.history(limit=10)

    def add_task(self, task, record_history=True):
        if task.task_id in self.tasks:
            raise ValueError(f"Task {task.title} already exists")
        if record_history:
            self.save_state("Add", task)
        self.tasks[task.task_id] = task
        self.queue.push(task)
        self.dependencies[task.task_id] = set()

    def create_cycle(self, task_id, prerequisite_id):
        stack = [prerequisite_id]
        checked_task = set()
        while stack:
            current_id = stack.pop()
            if current_id == task_id:
                return True
            if current_id not in checked_task:
                checked_task.add(current_id)
                current_dependancy = self.dependencies.get(current_id, set())
                for d in current_dependancy:
                    stack.append(d)

        return False

    def add_dependency(self, task_id, prerequisite_id):
        if task_id not in self.tasks or prerequisite_id not in self.tasks:
            raise ValueError("Both tasks must exist in the manager first ")

        if self.create_cycle(task_id, prerequisite_id):
            raise ValueError("Cannot add dependancy! ")

        self.dependencies[task_id].add(prerequisite_id)

    def get_all_depedancies(self, task_id):
        all_dependancies = set()

        def traverse(current_id):
            direct_deps = self.dependencies.get(current_id, set())
            for dep in direct_deps:
                if dep not in all_dependancies:
                    all_dependancies.add(dep)
                    traverse(dep)
        traverse(task_id)
        return all_dependancies

    def schedule(self):
        for task in self.queue:
            dependant_id = self.dependencies.get(task.task_id, set())
            can_start = True
            for pre_id in dependant_id:
                if not self.tasks[pre_id].is_completed:
                    can_start = False
                    break
            if can_start and not task.is_completed:
                yield task

    def group_tasks_by_category(self):
        all_tasks = list(self.tasks.values())
        sorted_tasks = sorted(all_tasks, key=lambda task: task.category)
        grouped_data = itertools.groupby(
            sorted_tasks, key=lambda task: task.category)
        group_task_dict = {}
        for category, group in grouped_data:
            group_task_dict[category] = list(group)
        return group_task_dict

    def save_task_json(self, filename="tasks.json"):
        try:

            with open(filename, "w") as file:
                json.dump(list(self.tasks.values()), file, cls=TaskEncoder)
            print(f"Successfully saved {len(self.tasks)} tasks to {filename}")

        except IOError as e:
            print(f"Failed to save tasks : {e}")

    def load_task_json(self, filename="tasks.json"):
        if not os.path.exists(filename):
            print(f"No file was saved to be loaded !.Starting afresh ")
            return

        try:
            with open(filename, "r") as file:
                raw_task = json.load(file)
                self.tasks.clear()
                self.queue = PriorityQueue()
                self.dependencies.clear()
                self.undo_stack.clear()
            for data in raw_task:
                priority = Priority[data["priority"]]
                deadline = datetime.fromisoformat(data["deadline"])
                temp_deadline = datetime.now() + timedelta(days=1)
                new_task = Task(title=data["title"],
                                description=data["description"],
                                priority=priority,
                                deadline=temp_deadline,
                                category=data["category"]
                                )
                new_task._deadline = deadline
                new_task.is_completed = data.get("is_completed", False)
                saved_uuid = uuid.UUID(data["task_id"])
                new_task._meta = Task_meta_data(
                    task_id=saved_uuid, created_date=new_task._meta.created_date)

                for tag in data.get("tags", []):
                    new_task.add_tag(tag)

                self.add_task(new_task, record_history=False)
            print(
                f"Successfully loaded: {len(raw_task)} tasks from {filename} !")
        except FileNotFoundError:
            print("Error:The file could not be found")
        except json.JSONDecodeError:
            print("Error: JSON file is corrupted ")
        except KeyError as e:
            print(f"Error:The JSON file is missing required data : {e} ")
