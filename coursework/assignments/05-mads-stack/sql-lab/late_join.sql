WITH word_counts AS (
    SELECT s.wordid,
           COUNT(DISTINCT s.synsetid) AS total_synsets,
           COUNT(*) AS total_senses,
           COUNT(DISTINCT syn.domainid) AS distinct_domains,
           COUNT(DISTINCT syn.posid) AS distinct_posids
    FROM senses AS s JOIN synsets AS syn ON syn.synsetid = s.synsetid
    GROUP BY s.wordid
    HAVING total_synsets >= 2 AND distinct_domains >= 2 AND total_senses >= 2
),
shortlist AS MATERIALIZED (
    SELECT c.*, w.word
    FROM word_counts AS c JOIN words AS w ON w.wordid = c.wordid
    ORDER BY total_senses DESC, total_synsets DESC, distinct_domains DESC, c.wordid ASC
    LIMIT 500
),
ranked AS (
    SELECT wordid, synsetid, COUNT(*) AS sense_count,
           ROW_NUMBER() OVER (
               PARTITION BY wordid ORDER BY COUNT(*) DESC, synsetid ASC
           ) AS ranking
    FROM senses
    WHERE wordid IN (SELECT wordid FROM shortlist)
    GROUP BY wordid, synsetid
)
SELECT t.wordid AS word_id, t.word, t.total_synsets, t.total_senses,
       t.distinct_domains, t.distinct_posids, r.synsetid AS top_synsetid,
       r.sense_count AS top_synset_sense_count
FROM shortlist AS t JOIN ranked AS r ON r.wordid = t.wordid AND r.ranking = 1
ORDER BY t.total_senses DESC, t.total_synsets DESC, t.distinct_domains DESC, t.wordid ASC;
