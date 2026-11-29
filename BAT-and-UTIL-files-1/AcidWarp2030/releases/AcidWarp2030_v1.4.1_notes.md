# AcidWarp 2030 v1.4.1

Status requests exit without displaying a modal output dialog when a console is unavailable. They report Stopped when no instance is running, query the active instance when present, and give an error after a short timeout if the controller cannot respond. Use the documented PowerShell pipeline to wait for and capture output.
