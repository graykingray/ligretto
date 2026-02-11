# class PersistentMessageBus:
import multiprocessing
import time


class EventBus:
    def __init__(self, event_queue):
        self.subscribers = {}
        self.event_queue = event_queue

    def subscribe(self, event_type, callback):
        if event_type not in self.subscribers:
            self.subscribers[event_type] = []
        self.subscribers[event_type].append(callback)

    def publish(self, event_type, data=None):
        if event_type in self.subscribers:
            for callback in self.subscribers[event_type]:
                callback(data)

        # Put the event into the shared event queue
        self.event_queue.put((event_type, data))


def subprocess_worker(event_queue):
    # Creating an event bus instance for the subprocess
    subprocess_event_bus = EventBus(event_queue)

    # Example subscriber in the subprocess
    def subprocess_subscriber(data):
        print(f"Subprocess received event with data: {data}")

    # Subscribe the subprocess subscriber to an event
    subprocess_event_bus.subscribe("all", subprocess_subscriber)

    while True:
        # Check for events from the main process
        try:
            event_type, data = event_queue.get_nowait()
            subprocess_event_bus.publish(event_type, data)
        except queue.Empty:
            pass

        # Do other subprocess work
        time.sleep(1)


if __name__ == "__main__":
    import queue

    # Create a multiprocessing queue for inter-process communication
    event_queue = multiprocessing.Queue()

    # Start the subprocess
    subprocess = multiprocessing.Process(target=subprocess_worker, args=(event_queue,))
    subprocess.start()

    # Creating an event bus instance for the main process
    main_event_bus = EventBus(event_queue)

    # Example subscriber in the main process
    def main_subscriber(data):
        print(f"Main process received event with data: {data}")

    # Subscribe the main subscriber to an event
    main_event_bus.subscribe("main_event", main_subscriber)

    # Publish an event from the main process
    main_event_bus.publish("main_event", {"message": "Hello from the main process"})

    # Wait for the subprocess to finish
    subprocess.join()
