import time

class Node:
    def __init__(self, key, value, expires_at=None):
        self.key = key
        self.value = value
        self.expires_at = expires_at
        self.prev = None
        self.next = None


class LRUCache:
    def __init__(self, capacity: int):
        self.capacity = capacity
        self.cache = {}
        self.head = Node(0, 0)
        self.tail = Node(0, 0)
        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node):
        prev_node = node.prev
        next_node = node.next
        prev_node.next = next_node
        next_node.prev = prev_node

    def _add_to_front(self, node):
        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node
        self.head.next = node

    def get(self, key):
        if key not in self.cache:
            return -1
        node = self.cache[key]
        if node.expires_at is not None and time.time() > node.expires_at:
            self._remove(node)
            del self.cache[key]
            return -1
        self._remove(node)
        self._add_to_front(node)
        return node.value

    def put(self, key, value, ttl=None):
        expires_at = time.time() + ttl if ttl is not None else None
        if key in self.cache:
            node = self.cache[key]
            node.value = value
            node.expires_at = expires_at
            self._remove(node)
            self._add_to_front(node)
            return
        if len(self.cache) >= self.capacity:
            lru_node = self.tail.prev
            self._remove(lru_node)
            del self.cache[lru_node.key]
        new_node = Node(key, value, expires_at)
        self.cache[key] = new_node
        self._add_to_front(new_node)
    def delete(self, key):
        if key in self.cache:
            node = self.cache[key]
            self._remove(node)
            del self.cache[key]