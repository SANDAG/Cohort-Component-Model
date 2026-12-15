SELECT 
      [run_id]
      ,[year]
      ,[age]
      ,[enrollment_category]
      ,[enrollment]
      ,[rate_enrollment]
FROM [outputs].[enrollment]
WHERE [run_id] = {run_id}