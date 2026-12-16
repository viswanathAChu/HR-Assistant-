# HR Finance Assistant — India-focused synthetic dataset

## Purpose
Medium-sized relational CSV dataset for development/testing of an HR Finance Assistant using Azure SQL, FastAPI, RAG and AI agents.

## Contents
- departments.csv: 8 departments
- employees.csv: 500 fictional employees
- payroll.csv: 3,000 employee-month records (Jan–Jun 2026)
- attendance.csv: weekday attendance sample for May 2026
- leave.csv: 800 synthetic leave requests
- reimbursements.csv: 600 synthetic expense claims
- salary_components.csv: salary component reference list
- documents.csv: document catalogue with official India reference links and fictional internal-policy placeholders
- data_dictionary.csv: column-level data dictionary

## Important safety and accuracy notes
1. All employee names, email addresses, employment records, salaries, attendance, leave and claims are synthetic.
2. Email addresses use the reserved example.com domain. No phone numbers, bank account numbers, Aadhaar, PAN or other government identifiers are included.
3. Payroll amounts and deductions are illustrative demo values. The fields employee_pf_demo, professional_tax_demo and tds_demo are NOT statutory calculations and must not be used for real payroll, tax, PF or compliance.
4. This is not legal, tax or payroll advice. Before using official rules in a production assistant, validate current central and state rules with qualified HR/payroll/legal personnel.
5. Company leave, reimbursement and attendance rules are not universal Indian law. The documents.csv entries marked "Fictional internal policy required" are placeholders; create clearly labelled sample policies or use company-approved documents.
6. The dataset is designed for development, not production use.

## Suggested load order
1. departments.csv (department IDs are fixed; manager IDs reference employees)
2. employees.csv
3. salary_components.csv
4. payroll.csv
5. attendance.csv
6. leave.csv
7. reimbursements.csv
8. documents.csv

For strict foreign-key loading, create the tables first, load employees and departments with deferred FK checks or load employees before adding department manager constraints. The employees.manager_employee_id references employees.employee_id and can be nullable.

## Suggested primary and foreign keys
- departments.department_id: PK
- employees.employee_id: PK
- employees.department_id -> departments.department_id
- employees.manager_employee_id -> employees.employee_id (nullable)
- departments.manager_employee_id -> employees.employee_id (nullable)
- payroll.payroll_id: PK; payroll.employee_id -> employees.employee_id
- attendance.attendance_id: PK; attendance.employee_id -> employees.employee_id
- leave.leave_id: PK; leave.employee_id -> employees.employee_id
- reimbursements.claim_id: PK; reimbursements.employee_id -> employees.employee_id
- documents.document_id: PK
- salary_components.component_code: PK

## Official reference sources for the India knowledge base
- Ministry of Labour & Employment — Labour Codes: https://www.labour.gov.in/offerings/schemes-and-services/details/labour-codes-gzNzQzMtQWa
- Income Tax Department — TDS rates: https://www.incometaxindia.gov.in/w/tds-rates-1
- Income Tax e-Filing — TDS compliance: https://www.incometax.gov.in/iec/foportal/help/all-topics/e-filing-services/tds-compliance

Download current official documents from the source pages. Labour rules may involve central and state rules; verify Kerala/state applicability when relevant. Tax-year rules change, so do not hard-code rates from old examples.

## External sample dataset references (optional)
- HR Sample Database (CC0): https://databasesample.com/datasets/hr-sample-database
- Employees and Payroll (CC0): https://databasesample.com/datasets/employees-and-payroll
- HR People Analytics (CC0): https://www.misata.studio/datasets/hr-people-analytics

The CSVs in this ZIP are generated synthetic data and are not copied from these external datasets.


## Updated 150-employee version

This version contains exactly 150 synthetic employees (EMP0001–EMP0150). The first five employee names are Abuthahir, Hafiz, Aakhil, Viswa, and Afran. Employee-linked payroll, attendance, leave, and reimbursement records have been filtered to those 150 employee IDs and foreign-key checks have been run. See `validation_report.json` for the validation results. The named records remain fictional/demo records and use example.com email addresses.
