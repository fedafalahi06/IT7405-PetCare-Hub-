"""
TASK 2 - MongoDB demonstration script for PetCare Hub
=====================================================
Run (with the virtual environment active, after `python manage.py seed_demo`):

    python mongodb_scripts/task2_mongodb_demo.py

It talks to MongoDB directly with PyMongo (the same driver Django uses
underneath) and shows:
  1. CREATE  - insert_one, insert_many
  2. READ    - equality match, field selection (projection), comparison
               operators, $in, array match, embedded-field match, sort/limit
  3. UPDATE  - update_one, update_many, $push to an array, replace_one
  4. DELETE  - delete_one, delete_many
  5. INDEX   - create an index and compare before/after
  6. EXPLAIN - two representative queries with explain("executionStats")

Each step prints the equivalent mongosh command so you can paste it into
the report or re-run it in MongoDB Compass > "MONGOSH" tab.
All demo documents are tagged {demo: true} and removed at the end, so the
app's real data is left untouched.
"""
import os
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from pprint import pformat

from bson import Decimal128
from pymongo import ASCENDING, DESCENDING, MongoClient

URI = os.environ.get("MONGODB_URI", "mongodb://localhost:27017/")
DB_NAME = os.environ.get("MONGODB_DB", "petcare_hub")

db = MongoClient(URI)[DB_NAME]


def title(text):
    print("\n" + "=" * 78 + f"\n{text}\n" + "=" * 78)


def show(mongosh, result):
    print(f"\nmongosh> {mongosh}")
    print(pformat(result, width=110, sort_dicts=False))


def plan_summary(explain):
    """Pull the interesting numbers out of an explain('executionStats') result."""
    stats = explain["executionStats"]
    winning = explain["queryPlanner"]["winningPlan"]
    # newer MongoDB versions wrap the plan in queryPlan (slot-based engine)
    winning = winning.get("queryPlan", winning)

    stages = []
    node = winning
    while node:
        label = node["stage"]
        if "indexName" in node:
            label += f" ({node['indexName']})"
        stages.append(label)
        node = node.get("inputStage")

    return {
        "winningPlan (top -> bottom)": " -> ".join(stages),
        "nReturned": stats["nReturned"],
        "totalKeysExamined": stats["totalKeysExamined"],
        "totalDocsExamined": stats["totalDocsExamined"],
        "executionTimeMillis": stats["executionTimeMillis"],
        "rejectedPlans": len(explain["queryPlanner"].get("rejectedPlans", [])),
    }


if db.pets.count_documents({}) == 0:
    sys.exit("No data found. Run `python manage.py seed_demo` first.")

sara = db.auth_user.find_one({"username": "sara"}, {"_id": 1})
owner_id = sara["_id"]

# --------------------------------------------------------------------------
title("0. DATABASE & COLLECTIONS")
show("show collections", sorted(c for c in db.list_collection_names() if not c.startswith(("django_", "auth_"))))
show("db.orders.findOne()  // an order with EMBEDDED items and address", db.orders.find_one())

# --------------------------------------------------------------------------
title("1. CREATE")
res = db.pets.insert_one({
    "owner_id": owner_id,                 # ObjectId  - reference to auth_user
    "name": "Demo Rex",                   # String
    "species": "dog",
    "breed": "Beagle",
    "birth_date": datetime(2022, 3, 1),   # Date
    "weight_kg": Decimal128("12.40"),     # Decimal128 - exact decimal numbers
    "allergies": ["beef"],                # Array of strings
    "created_at": datetime.now(),
    "demo": True,                         # Boolean
})
show('db.pets.insertOne({owner_id: ObjectId("..."), name: "Demo Rex", species: "dog", '
     'breed: "Beagle", birth_date: ISODate("2022-03-01"), weight_kg: NumberDecimal("12.40"), '
     'allergies: ["beef"], demo: true})', {"acknowledged": res.acknowledged, "insertedId": res.inserted_id})
rex_id = res.inserted_id

res = db.products.insert_many([
    {"name": "Demo Chew Rope", "category": "toys", "description": "demo", "price": Decimal128("2.500"),
     "stock": 12, "image_url": "", "tags": ["dog", "rope"], "is_active": True, "demo": True},
    {"name": "Demo Catnip Mouse", "category": "toys", "description": "demo", "price": Decimal128("1.250"),
     "stock": 30, "image_url": "", "tags": ["cat"], "is_active": True, "demo": True},
    {"name": "Demo Travel Bowl", "category": "health", "description": "demo", "price": Decimal128("3.000"),
     "stock": 8, "image_url": "", "tags": ["travel"], "is_active": True, "demo": True},
])
show('db.products.insertMany([{name: "Demo Chew Rope", ...}, {name: "Demo Catnip Mouse", ...}, '
     '{name: "Demo Travel Bowl", ...}])', {"acknowledged": res.acknowledged, "insertedIds": res.inserted_ids})

# --------------------------------------------------------------------------
title("2. READ")
show('db.pets.find({species: "cat"})   // equality match',
     list(db.pets.find({"species": "cat"})))
show('db.pets.find({owner_id: ObjectId("...")}, {name: 1, species: 1, _id: 0})   // field selection (projection)',
     list(db.pets.find({"owner_id": owner_id}, {"name": 1, "species": 1, "_id": 0})))
show('db.products.find({price: {$lt: NumberDecimal("3")}}, {name: 1, price: 1, _id: 0}).sort({price: 1})   // comparison + sort',
     list(db.products.find({"price": {"$lt": Decimal128("3")}}, {"name": 1, "price": 1, "_id": 0}).sort("price", 1)))
show('db.products.find({category: {$in: ["beds", "collars"]}}, {name: 1, category: 1, _id: 0})   // $in',
     list(db.products.find({"category": {"$in": ["beds", "collars"]}}, {"name": 1, "category": 1, "_id": 0})))
show('db.products.find({tags: "cat"}, {name: 1, tags: 1, _id: 0})   // match a value inside an ARRAY',
     list(db.products.find({"tags": "cat"}, {"name": 1, "tags": 1, "_id": 0})))
show('db.owners.find({"address.city": "Manama"}, {phone: 1, address: 1, _id: 0})   // match an EMBEDDED field (dot notation)',
     list(db.owners.find({"address.city": "Manama"}, {"phone": 1, "address": 1, "_id": 0})))
show('db.orders.find({"items.product_name": "Squeaky Bone Toy"}, {total: 1, status: 1})   // match inside embedded ARRAY of documents',
     list(db.orders.find({"items.product_name": "Squeaky Bone Toy"}, {"total": 1, "status": 1})))
show('db.appointments.countDocuments({status: "completed"})',
     db.appointments.count_documents({"status": "completed"}))

# --------------------------------------------------------------------------
title("3. UPDATE")
res = db.pets.update_one({"_id": rex_id}, {"$set": {"weight_kg": Decimal128("12.90"), "breed": "Beagle mix"}})
show('db.pets.updateOne({_id: ObjectId("...")}, {$set: {weight_kg: NumberDecimal("12.90"), breed: "Beagle mix"}})',
     {"matchedCount": res.matched_count, "modifiedCount": res.modified_count})

res = db.pets.update_one({"_id": rex_id}, {"$push": {"allergies": "pollen"}})
show('db.pets.updateOne({_id: ObjectId("...")}, {$push: {allergies: "pollen"}})   // add to an array',
     {"matchedCount": res.matched_count, "modifiedCount": res.modified_count,
      "allergies now": db.pets.find_one({"_id": rex_id})["allergies"]})

res = db.products.update_many({"demo": True, "category": "toys"}, {"$inc": {"stock": 5}})
show('db.products.updateMany({demo: true, category: "toys"}, {$inc: {stock: 5}})   // update MULTIPLE documents',
     {"matchedCount": res.matched_count, "modifiedCount": res.modified_count})

res = db.products.replace_one(
    {"name": "Demo Travel Bowl"},
    {"name": "Demo Collapsible Travel Bowl", "category": "health", "description": "Silicone, folds flat",
     "price": Decimal128("3.500"), "stock": 15, "image_url": "", "tags": ["travel", "silicone"],
     "is_active": True, "demo": True},
)
show('db.products.replaceOne({name: "Demo Travel Bowl"}, {name: "Demo Collapsible Travel Bowl", price: NumberDecimal("3.500"), ...})',
     {"matchedCount": res.matched_count, "modifiedCount": res.modified_count,
      "document now": db.products.find_one({"name": "Demo Collapsible Travel Bowl"}, {"_id": 0})})

# --------------------------------------------------------------------------
title("4. DELETE")
res = db.pets.delete_one({"_id": rex_id})
show('db.pets.deleteOne({_id: ObjectId("...")})', {"deletedCount": res.deleted_count})
res = db.products.delete_many({"demo": True})
show('db.products.deleteMany({demo: true})', {"deletedCount": res.deleted_count})

# --------------------------------------------------------------------------
title("5 & 6. INDEXES AND QUERY ANALYSIS WITH explain('executionStats')")
show("db.appointments.getIndexes()", [{"name": i["name"], "key": dict(i["key"])} for i in db.appointments.list_indexes()])
total = db.appointments.estimated_document_count()
print(f"\nThe appointments collection holds {total} documents.")

# ---- Query 1: staff dashboard - pending appointments, soonest first ----
print("\n" + "-" * 78)
print("QUERY 1 - Staff dashboard: pending vet appointments, soonest first")
print("-" * 78)
q1 = {"status": "pending"}
print('mongosh> db.appointments.find({status: "pending"}).sort({scheduled_at: 1})'
      '.hint({$natural: 1}).explain("executionStats")   // forced full scan, for comparison')
e = db.appointments.find(q1).sort("scheduled_at", ASCENDING).hint([("$natural", 1)]).explain()
print(pformat(plan_summary(e), sort_dicts=False))

print('\nmongosh> db.appointments.find({status: "pending"}).sort({scheduled_at: 1}).explain("executionStats")')
e = db.appointments.find(q1).sort("scheduled_at", ASCENDING).explain()
print(pformat(plan_summary(e), sort_dicts=False))
print("Index used: appt_status_date_idx {status: 1, scheduled_at: 1} (defined in vet/models.py Meta.indexes)")

# ---- Query 2: pet profile page - one pet's latest 20 appointments ----
print("\n" + "-" * 78)
print("QUERY 2 - Pet profile page: a pet's 20 most recent appointments")
print("-" * 78)
max_pet = db.pets.find_one({"name": "Max"}, {"_id": 1})["_id"]
q2 = {"pet_id": max_pet}
if "appt_pet_date_idx" in db.appointments.index_information():
    db.appointments.drop_index("appt_pet_date_idx")

print('mongosh> db.appointments.find({pet_id: ObjectId("...")}).sort({scheduled_at: -1}).limit(20)'
      '.explain("executionStats")   // BEFORE the compound index')
e = db.appointments.find(q2).sort("scheduled_at", DESCENDING).limit(20).explain()
print(pformat(plan_summary(e), sort_dicts=False))

name = db.appointments.create_index([("pet_id", ASCENDING), ("scheduled_at", DESCENDING)],
                                    name="appt_pet_date_idx")
print(f'\nmongosh> db.appointments.createIndex({{pet_id: 1, scheduled_at: -1}}, {{name: "appt_pet_date_idx"}})\n"{name}"')

print('\nmongosh> db.appointments.find({pet_id: ObjectId("...")}).sort({scheduled_at: -1}).limit(20)'
      '.explain("executionStats")   // AFTER the compound index')
e = db.appointments.find(q2).sort("scheduled_at", DESCENDING).limit(20).explain()
print(pformat(plan_summary(e), sort_dicts=False))

print("\nFull winningPlan for Query 2 (after index) - paste into the report if you want the raw output:")
wp = e["queryPlanner"]["winningPlan"]
print(pformat(wp.get("queryPlan", wp), width=110, sort_dicts=False))

print("\nDone. Demo documents were removed; the new index appt_pet_date_idx was kept.")
