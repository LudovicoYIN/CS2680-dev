WITH sense_counts AS MATERIALIZED (
    SELECT wordid, synsetid, COUNT(*) AS sense_count
    FROM senses
    GROUP BY wordid, synsetid
),
top_words AS MATERIALIZED (
    SELECT w.wordid AS word_id, w.word,
           COUNT(DISTINCT c.synsetid) AS total_synsets,
           SUM(c.sense_count) AS total_senses,
           COUNT(DISTINCT syn.domainid) AS distinct_domains,
           COUNT(DISTINCT syn.posid) AS distinct_posids
    FROM words AS w
    JOIN sense_counts AS c ON c.wordid = w.wordid
    JOIN synsets AS syn ON syn.synsetid = c.synsetid
    GROUP BY w.wordid, w.word
    HAVING total_synsets >= 2 AND distinct_domains >= 2 AND total_senses >= 2
    ORDER BY total_senses DESC, total_synsets DESC, distinct_domains DESC, word_id ASC
    LIMIT 500
),
ranked_senses AS (
    SELECT w.*, c.synsetid, c.sense_count,
           ROW_NUMBER() OVER (
               PARTITION BY w.word_id, w.word ORDER BY c.sense_count DESC, c.synsetid ASC
           ) AS ranking
    FROM top_words AS w JOIN sense_counts AS c ON c.wordid = w.word_id
)
SELECT word_id, word, total_synsets, total_senses, distinct_domains, distinct_posids,
       synsetid AS top_synsetid, sense_count AS top_synset_sense_count
FROM ranked_senses
WHERE ranking = 1
ORDER BY total_senses DESC, total_synsets DESC, distinct_domains DESC, word_id ASC;
