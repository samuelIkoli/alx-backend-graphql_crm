#!/bin/bash
set -euo pipefail

# Go to the Django project root (crm is the app folder; adjust if needed)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

LOG_FILE="/tmp/customer_cleanup_log.txt"

DELETED_COUNT="$(
python3 manage.py shell -c "
from datetime import timedelta
from django.utils import timezone
from django.db.models import Count
from crm.models import Customer

cutoff = timezone.now() - timedelta(days=365)

qs = (
    Customer.objects
    .annotate(order_count=Count('orders'))
    .filter(order_count=0, created_at__lt=cutoff)
)

deleted, _ = qs.delete()
print(deleted)
"
)"

echo "$(date '+%Y-%m-%d %H:%M:%S') - Deleted customers: ${DELETED_COUNT}" >> "$LOG_FILE"
 