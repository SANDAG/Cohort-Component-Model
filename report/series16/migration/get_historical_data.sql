-- Get historical migration data from the California Department of Finance
-- While pre-1991 data does exist, it is not segmented by foreign and domestic
SELECT
    [year],
    [net_migration],
    [net_foreign_immigration] AS [net_foreign],
    [net_domestic_migration] AS [net_domestic]
FROM [socioec_data].[ca_dof].[estimates_e6]
WHERE [fips] = '06073'
    AND (
        -- E-6: February 2005
        ([estimates_id] = 19 AND [year] BETWEEN 1990 AND 1999)
        -- E-6: December 2011
        OR ([estimates_id] = 20 AND [year] BETWEEN 2000 AND 2009)
        -- E-6: December 2021
        OR ([estimates_id] = 21 AND [year] BETWEEN 2010 AND 2019)
        -- E-6: 2020-2025 years released February 2026 (E-6_Report_July_2020-2025_Feb26_w.xlsx)
        OR ([estimates_id] = 28 AND [year] >= 2020)
    )
    AND [net_migration] IS NOT NULL
ORDER BY [year]