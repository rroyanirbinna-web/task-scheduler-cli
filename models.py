from enum import Enum
from datetime import datetime, timedelta
import uuid
from collections import namedtuple
from abc import ABC, abstractmethod


class Priority(Enum):
    HIGH = 1
    MEDIUM = 2
    LOW = 3


Task_meta_data = namedtuple("TaskMeta", ["task_id", "created_date"])


class TaskInterface(ABC):
    @abstractmethod
    def mark_completed(self):
        pass


class TagMixin:
    def add_tag(self, tag):
        if not isinstance(tag, str):
            raise TypeError("Tags must be strings!")
        if not hasattr(self, "tags"):
            self.tags = set()
        self.tags.add(tag.strip().lower())

    def remove_tag(self, tag):
        if not isinstance(tag, str):
            return
        tags_set = self.get_tags()
        tags_set.discard(tag.strip().lower())
        self.tags.discard(tag.lower())

    def get_tags(self):
        return getattr(self, "tags", set())


class Task(TaskInterface, TagMixin):
    total_tasks = 0

    def __init__(self, title, description, priority, deadline, category):
        if not isinstance(title, str) or not title.strip():
            raise ValueError("Task title cannot be empty! ")
        if not isinstance(category, str) or not category.strip():
            category = "General"
        self._meta = Task_meta_data(
            task_id=uuid.uuid4(), created_date=datetime.now())
        self.title = title
        self.description = description
        self.priority = priority
        self.deadline = deadline
        self.category = category
        Task.total_tasks += 1
        self.is_completed = False

    @property
    def deadline(self):
        return self._deadline

    @deadline.setter
    def deadline(self, new_deadline):
        if not isinstance(new_deadline, datetime):
            raise ValueError("Deadline must be a valid datetime object")
        if new_deadline.date() < datetime.now().date():
            raise ValueError("Deadline cannot be set in the past! ")
        self._deadline = new_deadline

    @property
    def task_id(self):
        return self._meta.task_id ### keep it away from updates

    @property
    def is_overdue(self):
        return datetime.now().date() > self.deadline.date()

    def __eq__(self, other):
        if not isinstance(other, Task):
            return False

        return self.task_id == other.task_id

    def __lt__(self, other):
        if not isinstance(other, Task):
            return NotImplemented
        if self.priority.value != other.priority.value:
            return self.priority.value < other.priority.value
        return self.deadline < other.deadline

    def mark_completed(self):
        self.is_completed = True


class RecurringTask(Task):
    def __init__(self, title, description, priority, deadline, category, recurrence):
        super().__init__(title, description, priority, deadline, category)
        if not self.valid_recurrence(recurrence):
            raise ValueError("Recurrence days must be positive!")
        self.recurrence = recurrence

    @staticmethod
    def valid_recurrence(days):
        return isinstance(days, int) and days > 0

    def mark_completed(self):
        super().mark_completed()
        next_deadline = self.deadline + timedelta(days=self.recurrence)
        return RecurringTask(title=self.title, description=self.description,
                             priority=self.priority,
                             deadline=next_deadline,
                             category=self.category,
                             recurrence=self.recurrence)

    @classmethod
    def string_pattern(cls, title, description, priority, deadline, category, pattern):
        if not isinstance(pattern, str):
            raise TypeError("Recurrence pattern must be a string! ")
        input = pattern.split()
        if len(input) == 3 and input[0].lower() == "every" and input[2].lower() == "days":
            try:
                days = int(input[1])
                return cls(title, description, priority, deadline, category, days)
            except ValueError:
                pass
        raise ValueError(
            "Input has to be in the format : 'every X days' where X is the number of days ")
