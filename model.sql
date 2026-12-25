-- One work item per event and report date. A later bulletin reopens review.
CREATE UNIQUE INDEX notice_key ON notice(source_row);
CREATE INDEX lookup ON notice(report_date,event_id);
CREATE VIEW queue AS
SELECT report_date,event_id,recalling_firm,topic,count(*) AS products,
       sum(exception) AS exceptions,
       sum(classification='Class I') AS class_i,
       count(distinct classification) AS classes
FROM notice GROUP BY report_date,event_id,recalling_firm,topic;
CREATE VIEW monthly AS
SELECT substr(report_date,1,7) AS month, sum(products) AS notices,
       count(*) AS cases,sum(products)-count(*) AS extra_setups,
       sum(class_i>0) AS class_i_cases,sum(exceptions) AS flagged
FROM queue GROUP BY 1;
