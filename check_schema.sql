SELECT
    TABLE_NAME,
    COLUMN_NAME,
    DATA_TYPE,
    IS_NULLABLE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME IN (
    'employees',
    'departments',
    'leave_records',
    'attendance',
    'payroll'
)
ORDER BY TABLE_NAME, ORDINAL_POSITION;