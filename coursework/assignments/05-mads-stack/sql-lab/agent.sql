SELECT
  w.wordid AS word_id,
  w.word AS word,
  total_synsets,
  total_senses,
  distinct_domains,
  distinct_posids,
  top_synsetid,
  top_synset_sense_count
FROM (
  SELECT
    w.wordid,
    w.word,
    COUNT(DISTINCT s.synsetid) AS total_synsets,
    COUNT(*) AS total_senses,
    COUNT(DISTINCT syn.domainid) AS distinct_domains,
    COUNT(DISTINCT syn.posid) AS distinct_posids
  FROM words w
  JOIN senses s ON w.wordid = s.wordid
  JOIN synsets syn ON s.synsetid = syn.synsetid
  GROUP BY w.wordid, w.word
  HAVING total_synsets >= 2
    AND distinct_domains >= 2
    AND total_senses >= 2
) w
JOIN (
  SELECT
    wordid,
    synsetid AS top_synsetid,
    cnt AS top_synset_sense_count
  FROM (
    SELECT
      s.wordid,
      s.synsetid,
      COUNT(*) AS cnt,
      ROW_NUMBER() OVER (
        PARTITION BY s.wordid
        ORDER BY COUNT(*) DESC, s.synsetid ASC
      ) AS rn
    FROM senses s
    GROUP BY s.wordid, s.synsetid
  )
  WHERE rn = 1
) t ON t.wordid = w.wordid
ORDER BY
  total_senses DESC,
  total_synsets DESC,
  distinct_domains DESC,
  word_id ASC
LIMIT 500;
