/* Run once in Azure SQL Database: employee_database */
IF COL_LENGTH('dbo.users', 'must_change_password') IS NULL
BEGIN
    ALTER TABLE dbo.users
    ADD must_change_password BIT NOT NULL
        CONSTRAINT DF_users_must_change_password DEFAULT (0);
END;
GO

/* Optional: mark an existing account as requiring a password change.
   Replace EMP0001 with the intended employee ID. */
-- UPDATE dbo.users SET must_change_password = 1 WHERE employee_id = 'EMP0001';
