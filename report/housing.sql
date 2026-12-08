SELECT 
      [run_id]
      ,[year]
      ,[structure_type]
      ,[hs]
      ,[hh]
FROM [outputs].[housing]
WHERE [run_id] = {run_id}