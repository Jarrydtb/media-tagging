import time

from application.task_manager import TaskManager, TaskStatus


def example_task(context, count):
    results = []

    for i in range(count):
        context.raise_if_cancelled()

        time.sleep(0.5)
        results.append(i)

        context.report_progress(
            i + 1,
            count,
            f"Processed {i + 1}",
        )

    return results


def on_event(event):
    print(event)


manager = TaskManager(
    max_workers=2,
    event_callback=on_event,
)

task_id = manager.submit(
    example_task,
    5,
)

task = manager.get_task(task_id)
while task.status != TaskStatus.CANCELLED and task.status != TaskStatus.COMPLETED:
    time.sleep(5)
    task = manager.get_task(task_id)

print(task)
manager.shutdown()