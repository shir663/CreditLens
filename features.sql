SELECT application,month,debt_ratio,cash_buffer,income_volatility,requested_ratio,
 history_months,
 CASE WHEN history_months>=6 THEN late_count*1.0/MIN(history_months,12) END AS late_rate,
 utilization,recent_inquiries,CASE WHEN history_months<6 THEN 1 ELSE 0 END AS thin_file,
 default_12m
FROM applications ORDER BY month,application;
