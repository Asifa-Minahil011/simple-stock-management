"""
Seed (or reset) synthetic data for tool runs. Safe to re-run: it wipes the
transfer-module tables first, so every run starts from identical data.

  M3_DB=/tmp/m3.sqlite3 DJANGO_SETTINGS_MODULE=tests.team.member3.settings_m3 \
      python tests/team/member3/tools/seed.py [--shops 20] [--stock 1000000]

Accounts (password for all: test-pass-123): manager, shop1 .. shopN, perf1 .. perfN
Items: SKU-1 .. SKU-5 (stock 10 000 000 unless --stock) and PERF-1.
"""
import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.team.member3.settings_m3")

import django  # noqa: E402

django.setup()

from django.contrib.auth.models import Group, User  # noqa: E402
from django.core.management import call_command  # noqa: E402

from stock_manager.models import Admin, Item, ShopItem, TransferItem  # noqa: E402

PASSWORD = "test-pass-123"

ap = argparse.ArgumentParser()
ap.add_argument("--shops", type=int, default=20)
ap.add_argument("--stock", type=int, default=10_000_000)
args = ap.parse_args()

call_command("migrate", run_syncdb=True, verbosity=0)
TransferItem.objects.all().delete()
ShopItem.objects.all().delete()
Item.objects.all().delete()
User.objects.all().delete()
Admin.objects.all().delete()
Admin.objects.create(id=1)

groups = {n: Group.objects.get_or_create(name=n)[0] for n in ("managers", "shop_users", "receive_mail")}
m = User.objects.create_user("manager", "manager@example.com", PASSWORD)
m.groups.add(groups["managers"])
for i in range(1, args.shops + 1):
    for prefix in ("shop", "perf"):
        u = User.objects.create_user(f"{prefix}{i}", f"{prefix}{i}@example.com", PASSWORD)
        u.groups.add(groups["shop_users"])
for i in range(1, 6):
    Item.objects.create(sku=f"SKU-{i}", description=f"Synthetic item {i}", retail_price="9.99", quantity=args.stock)
Item.objects.create(sku="PERF-1", description="Performance test item", retail_price="1.00", quantity=args.stock)
print(f"seeded: {User.objects.count()} users, {Item.objects.count()} items, db={os.environ.get('M3_DB', '/tmp/m3.sqlite3')}")
