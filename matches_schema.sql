CREATE TABLE matches (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    match_id INT,
    team_1 VARCHAR(100),
    team_2 VARCHAR(100),
    player_name VARCHAR(100),

    runs_scored INT,
    balls_faced INT,
    fours INT,
    sixes INT,
    strike_rate DECIMAL(6,2),

    wickets INT,
    economy DECIMAL(6,2),
    maidens INT
);
