-- Database: pagila (PostgreSql)
-- Task: 7 analytical queries in a single file

-- =================================================================
-- 1. Number of movies in each category (with category names) (DESC)
-- =================================================================
SELECT 
	fc.category_id, 
	c.name, 
	COUNT(*) AS film_category_count
FROM film_category fc 
JOIN category AS c
	ON c.category_id = fc.category_id
GROUP BY 
	fc.category_id, 
	c.name
ORDER BY 
	film_category_count DESC;


-- ===========================================================
-- 2. 10 actors whose movies rented the most (DESC)
-- ===========================================================

SELECT 
		a.actor_id,
		a.first_name,
		a.last_name,
		COUNT(r.rental_id) AS rental_count
FROM actor a
LEFT JOIN film_actor fa 
	ON a.actor_id = fa.actor_id
LEFT JOIN inventory i
	ON fa.film_id = i.film_id
LEFT JOIN rental r
	ON i.inventory_id = r.inventory_id
GROUP BY 
		a.actor_id,
		a.first_name,
		a.last_name
ORDER BY rental_count DESC,
		a.actor_id ASC
LIMIT 10;

-- ===========================================================
-- 3. Category of movies on which the most money was spent.
-- ===========================================================

SELECT
		fc.category_id,
		c.name,
		SUM(p.amount) AS total_amount
FROM film_category fc 
LEFT JOIN category c
	ON fc.category_id = c.category_id 
LEFT JOIN inventory i 
	ON i.film_id = fc.film_id
LEFT JOIN rental r
	ON r.inventory_id = i.inventory_id
LEFT JOIN payment p 
	ON p.rental_id = r.rental_id
GROUP BY 
		fc.category_id,
		c.name
ORDER BY total_amount DESC
LIMIT 1;


-- ============================================================
-- 4. Names of movies that are not in the inventory. (without using IN)
-- ============================================================

SELECT 
	f.title,
	f.film_id
FROM film f
LEFT JOIN inventory i
	ON f.film_id = i.film_id
WHERE i.inventory_id IS NULL;


-- ================================================================================
-- 5. Top 3 actors who have appeared the most in movies in the “Children” category
-- ================================================================================

-- using CTE to calculate rank
WITH ranked_actors AS (
	SELECT a.actor_id,
			a.first_name,
			a.last_name,
			c.name AS category_name,
			COUNT(DISTINCT fa.film_id) AS times_appeared,
			dense_rank() OVER (ORDER BY COUNT(DISTINCT fa.film_id) DESC) AS actors_rank
	FROM actor a
	JOIN film_actor fa
		ON a.actor_id = fa.actor_id
	JOIN film_category fc 
		ON fa.film_id = fc.film_id
	JOIN category c 
		ON fc.category_id = c.category_id
	WHERE c.name = 'Children'
	GROUP BY 
			a.actor_id,
			a.first_name,
			a.last_name,
			c.name
)
SELECT 
	actor_id,
	first_name,
	last_name,
	times_appeared
FROM ranked_actors ra
WHERE actors_rank <= 3
ORDER BY times_appeared DESC;

-- ==========================================================================================================
-- 6. Cities with the number of active and inactive customers (sort DESC by the number of inactive customers)
-- ==========================================================================================================

SELECT c.city_id,
		c.city,
		COUNT(*) FILTER (WHERE cu.active = 1) AS active_count,
		COUNT(*) FILTER (WHERE cu.active = 0) AS inactive_count
FROM city c
LEFT JOIN address a 
	ON c.city_id = a.city_id
LEFT JOIN customer cu
	ON a.address_id = cu.address_id
GROUP BY 
	c.city_id,
	c.city
ORDER BY inactive_count DESC,
		c.city_id;

-- ===========================================================================================================================
-- 7. the category of movies that have the highest number of total rental hours in the city and that start with the letter “a”.
-- + the same for cities that have a “-” in them (in one query)
-- ===========================================================================================================================

WITH city_film_rental AS (
	SELECT
		c.city,
		cat.category_id,
		cat.name AS category_name,
		SUM(EXTRACT(EPOCH FROM (r.return_date - r.rental_date)) / 3600.0) 
			FILTER (WHERE r.return_date IS NOT NULL) AS total_rental_hours
	FROM category cat
	LEFT JOIN film_category fc
		ON cat.category_id = fc.category_id
	LEFT JOIN inventory i
		ON i.film_id = fc.film_id
	LEFT JOIN rental r
		ON r.inventory_id = i.inventory_id
	LEFT JOIN customer cu
		ON r.customer_id = cu.customer_id
	LEFT JOIN address a
		ON cu.address_id = a.address_id
	LEFT JOIN city c
		ON a.city_id = c.city_id
	GROUP BY 
			c.city, 
			cat.category_id, 
			cat.name
),
top_with_a AS (
	SELECT
		'starts_with_a'::text AS city_group,
		category_id,
		category_name,
		ROUND(SUM(total_rental_hours), 2) AS total_rental_hours
	FROM city_film_rental 
	WHERE city ILIKE 'a%'
	GROUP BY 
		category_id,
		category_name
	ORDER BY total_rental_hours DESC, category_id ASC
	LIMIT 1		
),
top_with_dash AS (
	SELECT
		'contains_dash'::text AS city_group,
		category_id,
		category_name,
		ROUND(SUM(total_rental_hours), 2) AS total_rental_hours
	FROM city_film_rental 
	WHERE city LIKE '%-%'
	GROUP BY 
		category_id,
		category_name
	ORDER BY total_rental_hours DESC, category_id ASC
	LIMIT 1		
)
SELECT * FROM top_with_a 
UNION ALL
SELECT * FROM top_with_dash;
