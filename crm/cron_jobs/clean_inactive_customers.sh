#!/bin/bash
set -e

LOG_FILE="/tmp/customer_cleanup_log.txt"

DELETED_COUNT=$(
django-admin shell --settings=crm.settings -c "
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
)

echo \"$(date '+%Y-%m-%d %H:%M:%S') - Deleted customers: ${DELETED_COUNT}\" >> \"$LOG_FILE\"
