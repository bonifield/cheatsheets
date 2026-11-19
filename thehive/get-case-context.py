#!/usr/bin/env python3


# uv run get-case-context.py -c 1234


import argparse
import json
import os
import sys
from dotenv import load_dotenv
from thehive4py import TheHiveApi
# suppress the TLS warning
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


load_dotenv()
hive_url = os.getenv("hive_url")
hive_api = os.getenv("hive_api")

if not hive_url or not hive_api:
	sys.exit("'hive_url' or 'hive_api' missing from environment variables")


#==================================
# create TheHiveApi object
# https://thehive-project.github.io/TheHive4py/latest/reference/client/
#==================================

hive = TheHiveApi(
	url=hive_url,
	apikey=hive_api,
	organisation="homelab",
	verify=False,
)


#==================================
# get arguments
#==================================

def get_arguments():
	"""Retrieves argparse values."""
	parser = argparse.ArgumentParser(description="get case details")
	parser.add_argument("-c", "--case-number", dest="case_number", default="1", type=str, help="case number", required=True)
	return parser.parse_args()


args = get_arguments()


#==================================
# get a case, get observables, get tasks, get task logs
# https://thehive-project.github.io/TheHive4py/latest/reference/endpoints/#thehive4py.endpoints.case.CaseEndpoint.get
# https://thehive-project.github.io/TheHive4py/latest/reference/endpoints/#thehive4py.endpoints.observable.ObservableEndpoint.find
# https://thehive-project.github.io/TheHive4py/latest/reference/endpoints/#thehive4py.endpoints.case.CaseEndpoint.find_tasks
# https://thehive-project.github.io/TheHive4py/latest/reference/endpoints/#thehive4py.endpoints.task.TaskEndpoint.find_logs
#==================================

the_case =  hive.case.get(case_id=args.case_number)
case_title = the_case.get("title", "None")
case_number = the_case.get("number", "None")
case_id = the_case.get("_id", "None")
case_description = the_case.get("description", "None")
if len(case_description) == 0:
	case_description = "None"

# start forming the body
report_body = f"""
# TheHive Case {case_number}

## Metadata
- Title: {case_title}
- Internal ID: {case_id}

## Description
<description>
{case_description.strip()}
</description>
"""

# format observables
observables =  hive.case.find_observables(case_id=case_id)
obs = []
if observables:
	for o in observables:
		if o.get("data") and o.get("dataType"):
			obs.append(f"[{o['dataType']}] {o['data']}")
if len(obs) > 0:
	obs = "- " + "\n- ".join(obs)
else:
	obs = "None"

report_body += f"""
## Observables
{obs}
"""

# format tasks
tasks = hive.case.find_tasks(case_id=args.case_number)
if tasks:
	report_body += f"""
## Tasks
"""
	task_id = None
	for task in tasks:
		task_id = task.get("_id", "None")
		task_title = task.get("title", "None")
		if len(task_title) == 0:
			task_title = "None"
		task_description = task.get("description", "None")
		if len(task_description) == 0:
			task_description = "None"
		# format task logs
		tasklogs = hive.task.find_logs(task_id=task_id)
		if len(tasklogs) > 0:
			report_body += f"""
### Task ID: {task_id}
- Task Title: {task_title}
- Task Description: {task_description}
- Task Logs:
"""
			for task_log in tasklogs:
				task_log_id = task_log.get("_id", "None")
				task_log_message = task_log.get("message", "None")
				report_body += f"""  - Task Log ID {task_log_id}: {task_description}
"""

report_body = report_body.replace("string-to-sanitize", "")
print(report_body)


# expected output
'''
$ uv run get-case-context.py -c 1

# TheHive Case 1

## Metadata
- Title: 2026-11-18T23:09:50.901Z - test alert title
- Internal ID: ~4382864

## Description
<description>
Alert xyz triggered at 2026-11-18T23:09:50.901Z
---
This is an alert description body. Add useful data here. TheHive supports markdown.
---
| column 1 | column 2 |
| -- | -- |
| val 1 | val 2 |

- item 1
- item 2
- item 3
</description>

## Observables
- [ip] 8.8.8.8
- [domain] google.com
- [mail] admin@google.com

## Tasks

### Task ID: ~8720592
- Task Title: Task Two
- Task Description: Task Two Description
- Task Logs:
  - Task Log ID ~4550680: Task Two Description
  - Task Log ID ~8728784: Task Two Description

### Task ID: ~4399248
- Task Title: Task One
- Task Description: Task One Description
- Task Logs:
  - Task Log ID ~4640808: Task One Description
  - Task Log ID ~8732880: Task One Description
'''
