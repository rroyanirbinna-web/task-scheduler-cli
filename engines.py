from datetime import datetime
import statistics
from collections import Counter
import calendar


class task_Search_Engine:
    def __init__(self, task_search):
        self.task_search = task_search

    def filter_task(self, criteria):
        all_tasks = self.task_search.tasks.values()
        return filter(criteria, all_tasks)

    def transform_filtered_result(self, task_iterable):
        return list(map(lambda task: task.title, task_iterable))

    def multi_filter(self, priority=None, is_completed=None, tag=None):
        alltasks = self.task_search.tasks.values()
        filtered = [task for task in alltasks if (priority is None or task.priority == priority) and (
            is_completed is None or task.is_completed == is_completed) and (tag is None or (hasattr(task, "tags") and tag.lower() in task.tags))]
        return filtered


class CalendarGenerator:
    def __init__(self, task_manager):
        self.task_manager = task_manager

    def task_by_date(self):
        date_map = {}
        for task in self.task_manager.tasks.values():
            date_string = task.deadline.strftime("%Y-%m-%d")
            if date_string not in date_map:
                date_map[date_string] = []
            date_map[date_string].append(task)
        return date_map

    def show_tasks_date(self, date_string):
        try:
            date = datetime.strptime(date_string, "%Y-%m-%d")
            print(f"Checking schedule for : {date.strftime('%B %d,%Y ')}")
        except ValueError:
            print("Invalid date format .Use : YYYY-MM-DD ")

    def generate_monthly_view(self, year, month):
        try:
            date_map = self.task_by_date()
            weeks = calendar.monthcalendar(year, month)
            month_name = calendar.month_name[month]
            print(f"\n{month_name} {year}".center(70, "="))
            days_week = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
            header = "".join([day.center(10) for day in days_week])
            print(header)
            print("-" * 70)
            for week in weeks:
                date_row = ""
                task_row = ""
                for day in week:
                    if day == 0:
                        date_row += "".center(10)
                        task_row += "".center(10)
                    else:
                        date_str = f"{year}-{month:02d}-{day:02d}"
                        tasks_today = date_map.get(date_str, [])
                        date_row += f"{day}".ljust(10)
                        if tasks_today:
                            task_row += f"{len(tasks_today)}".ljust(10)
                        else:
                            task_row += "".ljust(10)
                print(date_row)
                print(task_row)
                print("-"*70)
        except calendar.IllegalMonthError:
            print(
                f"Error: '{month}' is not a valid month .Please use a number between 1 and 12 ")
        except Exception as e:
            print(f"Unexpected error occured : {e}")


class Taskstatsdashboard:
    def __init__(self, task_manager):
        self.manager = task_manager

    def generate_dashboard(self):
        all_tasks = list(self.manager.tasks.values())
        if not all_tasks:
            print("no tasks available to analyze")
            return
        completed_tasks = [t for t in all_tasks if t.is_completed]
        pending_tasks = [t for t in all_tasks if not t.is_completed]
        overdue_tasks = [
            t for t in pending_tasks if t.deadline < datetime.now()]
        total = len(all_tasks)
        completion_rate = len(completed_tasks)/total
        category_frequency = Counter([t.category for t in all_tasks])
        top_category = category_frequency.most_common(
            1)[0][0] if category_frequency else "None"
        most_delayed = sorted(overdue_tasks, key=lambda t: t.deadline)
        days_remaining = [
            (t.deadline-datetime.now()).days for t in pending_tasks]
        if days_remaining:
            average_days = statistics.mean(days_remaining)
            median_days = statistics.median(days_remaining)
            try:
                mode_days = statistics.mode(days_remaining)
            except statistics.StatisticsError:
                mode_days = 0
        else:
            average_days = median_days = mode_days = 0

        general_stats = {"Total Tasks": total, "Completion Rate": f"{completion_rate:.2%}",
                         "Total Overdue": len(overdue_tasks), }
        timing_stats = {"Total Days Work": sum(days_remaining), "Average Days Remaining": f"{average_days:.1f}", "Maximum Days Remaining": max(
            days_remaining) if days_remaining else 0, "Minimum Days Remaining": min(days_remaining) if days_remaining else 0, "Median Days": round(median_days), "Median Days": round(median_days), "Mode Days": mode_days}

        final_dashboard = general_stats | timing_stats | {
            "Top category": top_category}
        print("\n" + "=" * 45)
        print("📊 TASK STATISTICS DASHBOARD".center(45))
        print("=" * 45)
        for key, value in final_dashboard.items():
            print(f"{key.ljust(25)}: {value}")

        if most_delayed:
            print("-" * 45)
            print(f"⚠️ MOST DELAYED TASK: {most_delayed[0].title}")
            print(f"   Due: {most_delayed[0].deadline.strftime('%Y-%m-%d')}")
        print("=" * 45)

        return final_dashboard
