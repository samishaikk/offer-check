from django.dispatch import Signal

# Sent with scan_id=... when processing ends, whether it succeeded or failed.
scan_finished = Signal()