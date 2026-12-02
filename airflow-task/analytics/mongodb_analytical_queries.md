# MongoDB Analytical Queries

Database: `reviews_db`

Collection: `tiktok_reviews`

## 1. Top 5 Most Frequent Comments

Groups reviews by comment text (`content`), counts the number of occurrences, sorts in descending order, and returns the top 5 records.

```json
[
  {
    "$group": {
      "_id": "$content",
      "count": { "$sum": 1 }
    }
  },
  {
    "$sort": {
      "count": -1
    }
  },
  {
    "$limit": 5
  }
]
```

**Result:** [top_5_comments.json](results/top_5_comments.json)

## 2. Reviews with Comment Length Less Than 5 Characters

Filters documents where the text length in the `content` field is strictly less than 5 characters. The `$ifNull` and `$toString` operators prevent the query from failing on empty cells (`null`/`NaN`) left after stripping emojis and special characters, while `$strLenCP` accurately counts code points (including non-ASCII characters).

```json
[
  {
    "$match": {
      "$expr": {
        "$lt": [
          {
            "$strLenCP": {
              "$toString": { "$ifNull": ["$content", ""] }
            }
          },
          5
        ]
      }
    }
  }
]
```

**Sample output (first 20 records):** [short_comments_sample.json](results/short_comments_sample.json)

## 3. Average Daily Rating

Extracts the date in `YYYY-MM-DD` format from the string field `at` (first 10 characters via `$substrCP`), calculates the average rating (`score`) and total review count per day, and sorts the results chronologically.

```json
[
  {
    "$group": {
      "_id": { "$substrCP": ["$at", 0, 10] },
      "avg_rating": { "$avg": "$score" },
      "reviews_count": { "$sum": 1 }
    }
  },
  {
    "$sort": {
      "_id": 1
    }
  }
]
```

**Result:** [daily_avg_rating.json](results/daily_avg_rating.json)