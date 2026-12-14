/*
Use SANDAG's Official 2010-2019 Intercensal Estimates and 2020-2025 Estimates
to calculate 2010-2025 time series of Housing Module Controls. The Housing
Module allows the user to control the following metrics post-launch year.

    hh_mh - Total Mobile Home Households
    hs_mh - Total Mobile Home Housing Units
    hh_mf_pct - Multifamily structure type proportion of Non-Mobile Home Households
    hh_sf_pct - Single Family structure type proportion of Non-Mobile Home households
    vr_mf - Gross vacancy rate for Multifamily structure type
    vr_sf - Gross vacancy rate for Single Family structure type
    vr - Gross vacancy rate for all structure types
*/
SELECT
    [year],
    SUM(CASE WHEN [long_name] = 'Mobile Home' THEN [occupied] ELSE 0 END) AS [hh_mh],
    SUM(CASE WHEN [long_name] = 'Mobile Home' THEN [units] ELSE 0 END) AS [hs_mh],
    1.0 * SUM(CASE WHEN [long_name] = 'Multifamily' THEN [occupied] ELSE 0 END) / SUM(CASE WHEN [long_name] != 'Mobile Home' THEN [occupied] ELSE 0 END) AS [hh_mf_pct],
    1.0 * SUM(CASE WHEN [long_name] IN ('Single Family - Detached', 'Single Family - Multiple Unit') THEN [occupied] ELSE 0 END) / SUM(CASE WHEN [long_name] != 'Mobile Home' THEN [occupied] ELSE 0 END) AS [hh_sf_pct],
    1.0 * SUM(CASE WHEN [long_name] = 'Multifamily' THEN [vacant] ELSE 0 END) / SUM(CASE WHEN [long_name] = 'Multifamily' THEN [units] ELSE 0 END) AS [vr_mf],
    1.0 * SUM(CASE WHEN [long_name] IN ('Single Family - Detached', 'Single Family - Multiple Unit') THEN [vacant] ELSE 0 END) / SUM(CASE WHEN [long_name] IN ('Single Family - Detached', 'Single Family - Multiple Unit') THEN [units] ELSE 0 END) AS [vr_sf],
     1.0 * SUM([vacant]) / SUM([units]) AS [vr]
FROM [demographic_warehouse].[fact].[housing]
INNER JOIN [demographic_warehouse].[dim].[structure_type]
    ON [housing].[structure_type_id] = [structure_type].[structure_type_id]
WHERE [datasource_id] IN (56, 57)  -- 2010-2019 Intercensal Estimates and 2020-2025 Estimates
GROUP BY [year]
ORDER BY [year]