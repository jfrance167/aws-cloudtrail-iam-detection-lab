SELECT
  eventtime,
  useridentity.arn AS principal_arn,
  sourceipaddress,
  eventsource,
  eventname,
  errorcode,
  errormessage
FROM "<ATHENA_DATABASE>"."<CLOUDTRAIL_TABLE>"
WHERE year = '<YYYY>' AND month = '<MM>' AND day = '<DD>'
  -- Include all reported API errors, including denied calls.
  AND errorcode IS NOT NULL
ORDER BY from_iso8601_timestamp(eventtime);

