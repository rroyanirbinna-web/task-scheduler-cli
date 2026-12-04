import argparse
import shlex
from datetime import datetime, timedelta
from models import Task, Priority
from manager import TaskManager, NoMoreUndoError
from engines import CalendarGenerator, Taskstatsdashboard


def setup_parser():
    parser = argparse.ArgumentParser(
        description="Interactive Task scheduler CLI ")
    subparsers = parser.add_subparsers(
        dest="command", help="Available command ")
    add_parser = subparsers.add_parser("add", help="Add a new task")
    add_parser.add_argument("title", help="Title of task")
    add_parser.add_argument("priority", choices=[
                            "HIGH", "MEDIUM", "LOW"], help="Task priority")
    add_parser.add_argument("--category", default="General",
                            help="Optional = Task Category")
    add_parser.add_argument("--deadline", default=None,
                            # check for user
                            help="Optional - Deadline in YYYY-MM-DD format (default: 24h from now)")
    subparsers.add_parser("undo", help="Undo the last task operation")
    subparsers.add_parser("stats", help="Display Statistics Dashboard ")
    calendar_parser = subparsers.add_parser(
        "calendar", help="Display the monthly calendar")
    calendar_parser.add_argument(
        "--month", type=int, default=datetime.now().month, help="Month number(1-12)")
    calendar_parser.add_argument(
        "--year", type=int, default=datetime.now().year, help="Year (YYYY)")
    complete_parser = subparsers.add_parser(
        "complete", help="Mark a task as completed")
    complete_parser.add_argument("title", help="Title of the task to complete")
    subparsers.add_parser(
        "schedule", help="Show tasks ready to start, in priority order")
    return parser


def find_task(manager, title):
    for task in manager.tasks.values():
        if task.title.lower() == title.lower():
            return task
    return None


def handle_add(manager, args):
    priority_enum = Priority[args.priority]

    if getattr(args, "deadline", None):
        try:
            deadline = datetime.strptime(args.deadline, "%Y-%m-%d")
            if deadline.date() < datetime.now().date():
                print("Error: Deadline cannot be set in the past!")
                return
        except ValueError:
            print("Error: Invalid date format. Please use YYYY-MM-DD.")
            return
    else:
        deadline = datetime.now() + timedelta(days=1)

    new_task = Task(args.title, "CLI Generated Task",
                    priority_enum, deadline, args.category)
    manager.add_task(new_task)
    manager.save_task_json("tasks.json")
    print(
        f"Successfully Added '{args.title}' with {args.priority} priority (Due: {deadline.strftime('%Y-%m-%d')})")


def handle_undo(manager, args):
    try:
        operation, previous_state = manager.execute_undo()
        if operation == "Add":
            task_id = previous_state.task_id
            if task_id in manager.tasks:
                del manager.tasks[task_id]
                manager.queue._queue = [
                    t for t in manager.queue._queue if t.task_id != task_id]
                manager.dependencies.pop(task_id, None)
                manager.save_task_json("tasks.json")
                print(
                    f"Undid '{operation}': Removed task '{previous_state.title}'")
        elif operation == "Complete":
            task_id = previous_state.task_id
            if task_id in manager.tasks:
                manager.tasks[task_id].is_completed = previous_state.is_completed
                manager.save_task_json("tasks.json")
                print(
                    f"Undid '{operation}': '{previous_state.title}' is pending again")
    except NoMoreUndoError as e:
        print(f"Undo error: {e}")
    except Exception as e:
        print(f"Error during undo: {e}")


def handle_complete(manager, args):
    task = find_task(manager, args.title)
    if task is None:
        print(f"Error: No task found with title '{args.title}'")
        return
    if task.is_completed:
        print(f"'{task.title}' is already completed")
        return
    manager.save_state("Complete", task)
    task.mark_completed()
    manager.save_task_json("tasks.json")
    print(f"Marked '{task.title}' as completed")


def handle_schedule(manager, args):
    ready_tasks = list(manager.schedule())
    if not ready_tasks:
        print("No tasks are ready to start")
        return
    print("\nRecommended order:")
    for index, task in enumerate(ready_tasks, 1):
        print(f"{index}. {task.title} ({task.priority.name}) "
              f"Due: {task.deadline.strftime('%Y-%m-%d')}")


def handle_statistics(manager, args):
    dashboard = Taskstatsdashboard(manager)
    dashboard.generate_dashboard()


def handle_calendar(manager, args):
    calendar_generate = CalendarGenerator(manager)
    calendar_generate.generate_monthly_view(args.year, args.month)


def main():
    manager = TaskManager()
    manager.load_task_json("tasks.json")
    parser = setup_parser()
    dict_mapping = {
        "add": handle_add,
        "undo": handle_undo,
        "stats": handle_statistics,
        "calendar": handle_calendar,
        "complete": handle_complete,
        "schedule": handle_schedule
    }

    print("\n" + "="*50)
    print("Welcome to Task Scheduler! Type 'help' for commands or 'exit' to quit")
    print("="*50)

    while True:
        try:
            user_input = input("\nTaskCLI : ")
            if user_input.lower() in ['exit', 'quit']:
                print("Goodbye!")
                break
            if user_input.lower().strip() == 'help':
                parser.print_help()
                continue
            if not user_input.strip():
                continue
           # add basic format for user
            args_list = shlex.split(user_input)
            parsed_args = parser.parse_args(args_list)

            if parsed_args.command in dict_mapping:
                handler_function = dict_mapping[parsed_args.command]
                handler_function(manager, parsed_args)
            else:
                parser.print_help()

        except ValueError as ve:
            print(f"Input error: Please check your quotation marks ({ve})")
        except (KeyboardInterrupt, EOFError):
            print("\nForce Quitting!")
            break
        except SystemExit:
            pass
        except Exception as e:
            print(f"Error: {e}")


if __name__ == "__main__":  # check this part
    main()
