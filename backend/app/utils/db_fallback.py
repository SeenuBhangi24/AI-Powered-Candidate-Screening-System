import os
import json
import uuid
import datetime
from typing import Dict, Any, List, Optional
from backend.app.utils.logger import logger

class MockCursor:
    def __init__(self, items: List[Dict[str, Any]]):
        self.items = list(items)

    def sort(self, key_or_list, direction=None):
        # Basic sorting support
        # key_or_list can be "timestamp" or [("timestamp", -1)]
        if isinstance(key_or_list, list):
            key = key_or_list[0][0]
            descending = key_or_list[0][1] == -1
        else:
            key = key_or_list
            descending = direction == -1
            
        def sort_val(item):
            val = item.get(key)
            if val is None:
                return ""
            return str(val)

        self.items.sort(key=sort_val, reverse=descending)
        return self

    def __aiter__(self):
        return self

    async def __anext__(self):
        if not self.items:
            raise StopAsyncIteration
        return self.items.pop(0)

    async def to_list(self, length: Optional[int] = None) -> List[Dict[str, Any]]:
        if length is not None:
            return self.items[:length]
        return self.items

class MockCollection:
    def __init__(self, name: str, filepath: str):
        self.name = name
        self.filepath = filepath
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.filepath):
            with open(self.filepath, 'w') as f:
                json.dump([], f)

    def _read_data(self) -> List[Dict[str, Any]]:
        try:
            if not os.path.exists(self.filepath):
                return []
            with open(self.filepath, 'r', encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading local db file {self.filepath}: {e}")
            return []

    def _write_data(self, data: List[Dict[str, Any]]):
        try:
            # Custom encoder to convert datetimes to ISO strings
            def default_serializer(obj):
                if isinstance(obj, (datetime.date, datetime.datetime)):
                    return obj.isoformat()
                return str(obj)

            with open(self.filepath, 'w', encoding="utf-8") as f:
                json.dump(data, f, indent=2, default=default_serializer)
        except Exception as e:
            logger.error(f"Error writing to local db file {self.filepath}: {e}")

    def _matches(self, doc: Dict[str, Any], query: Dict[str, Any]) -> bool:
        if not query:
            return True
        for k, v in query.items():
            # Simple handle for $or
            if k == "$or":
                # v is list of subqueries
                or_match = False
                for subq in v:
                    if self._matches(doc, subq):
                        or_match = True
                        break
                if not or_match:
                    return False
                continue
                
            doc_val = doc.get(k)
            if isinstance(v, dict):
                # handle operators like $in
                for op, op_val in v.items():
                    if op == "$in" and isinstance(op_val, list):
                        if doc_val not in op_val:
                            return False
                    elif op == "$gt":
                        if doc_val is None or not (doc_val > op_val):
                            return False
                    elif op == "$lt":
                        if doc_val is None or not (doc_val < op_val):
                            return False
            else:
                if doc_val != v:
                    return False
        return True

    async def insert_one(self, document: Dict[str, Any]):
        data = self._read_data()
        doc = dict(document)
        if '_id' not in doc:
            doc['_id'] = str(uuid.uuid4())
        
        # Serialize datetime fields before insertion to ensure matching types
        for k, v in list(doc.items()):
            if isinstance(v, (datetime.date, datetime.datetime)):
                doc[k] = v.isoformat()
                
        data.append(doc)
        self._write_data(data)
        
        class InsertResult:
            inserted_id = doc['_id']
        return InsertResult()

    async def find_one(self, query: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data = self._read_data()
        for doc in data:
            if self._matches(doc, query):
                return doc
        return None

    async def update_one(self, query: Dict[str, Any], update: Dict[str, Any], upsert: bool = False):
        data = self._read_data()
        updated = False
        
        set_data = update.get('$set', {})
        push_data = update.get('$push', {})
        unset_data = update.get('$unset', {})
        
        # Format datetime values in sets and pushes
        for k, v in list(set_data.items()):
            if isinstance(v, (datetime.date, datetime.datetime)):
                set_data[k] = v.isoformat()

        for doc in data:
            if self._matches(doc, query):
                # Apply $set
                for sk, sv in set_data.items():
                    doc[sk] = sv
                # Apply $push
                for pk, pv in push_data.items():
                    if pk not in doc:
                        doc[pk] = []
                    # handle $each
                    if isinstance(pv, dict) and '$each' in pv:
                        doc[pk].extend(pv['$each'])
                    else:
                        doc[pk].append(pv)
                # Apply $unset
                for uk in unset_data.keys():
                    doc.pop(uk, None)
                updated = True
                break
                
        if not updated and upsert:
            doc = dict(query)
            for sk, sv in set_data.items():
                doc[sk] = sv
            for pk, pv in push_data.items():
                if isinstance(pv, dict) and '$each' in pv:
                    doc[pk] = list(pv['$each'])
                else:
                    doc[pk] = [pv]
            if '_id' not in doc:
                doc['_id'] = str(uuid.uuid4())
            data.append(doc)
            updated = True
            
        self._write_data(data)
        
        class UpdateResult:
            modified_count = 1 if updated else 0
            matched_count = 1 if updated else 0
        return UpdateResult()

    def find(self, query: Optional[Dict[str, Any]] = None) -> MockCursor:
        data = self._read_data()
        query = query or {}
        results = [doc for doc in data if self._matches(doc, query)]
        return MockCursor(results)

    async def delete_one(self, query: Dict[str, Any]):
        data = self._read_data()
        initial_len = len(data)
        data = [doc for doc in data if not self._matches(doc, query)]
        self._write_data(data)
        
        class DeleteResult:
            deleted_count = initial_len - len(data)
        return DeleteResult()

class MockDatabase:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        os.makedirs(data_dir, exist_ok=True)
        self._collections = {}

    def get_collection(self, name: str):
        if name not in self._collections:
            filepath = os.path.join(self.data_dir, f"{name}.json")
            self._collections[name] = MockCollection(name, filepath)
        return self._collections[name]

    def __getitem__(self, name: str):
        return self.get_collection(name)
