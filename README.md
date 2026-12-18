# EE draw alerts

Checks the IRCC Express Entry rounds JSON every 5 minutes (Mon-Fri, 9am-5pm Toronto)
and sends a push notification via ntfy.sh when a new draw appears.
The ntfy topic is stored in the `NTFY_TOPIC` repository secret.
