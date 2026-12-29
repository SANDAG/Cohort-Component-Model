/* This query will be used to get the population distributions for each race/ethnicity
in each year from 2025 to 2050 from the California Department of Finance Vintage
2026 population projections.
*/
SELECT 
    CASE [race/ethnicity]
        WHEN 'American Indian or Alaska Native, Non-Hispanic' THEN 'Non-Hispanic, American Indian or Alaska Native'
        WHEN 'Asian, Non-Hispanic' THEN 'Non-Hispanic, Asian'
        WHEN 'Black, Non-Hispanic' THEN 'Non-Hispanic, Black'
        WHEN 'Hispanic (any race)' THEN 'Hispanic'
        WHEN 'Native Hawaiian or Pacific Islander, Non-Hispanic' THEN 'Non-Hispanic, Hawaiian or Pacific Islander'
        WHEN 'Multiracial (two or more of above races), Non-Hispanic' THEN 'Non-Hispanic, Two or More Races'
        WHEN 'White, Non-Hispanic' THEN 'Non-Hispanic, White'
    END AS [ethnicity]
    ,[year]
    ,CAST(
        SUM([population]) * 1.0 / SUM(SUM([population])) 
        OVER (PARTITION BY [year]) AS DECIMAL(10, 4)) AS [pop_dist]
FROM [socioec_data].[ca_dof].[projections_p3]
WHERE [projections_id] = 16 
    AND [fips] = 06073 
    AND [age] BETWEEN 15 AND 44
    AND [year] BETWEEN 2025 AND 2050
    AND [sex] = 'Female'
GROUP BY [race/ethnicity], [year]
ORDER BY [year]