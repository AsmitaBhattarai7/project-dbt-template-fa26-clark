
  
    
    
# ============================================================
# market_volatility_metrics
# DS Mart: per-symbol statistical features for risk modeling
# Grain: SYMBOL (one row per stock ticker)
# Source: dbt.ref('fct_daily_stocks')
# Client: Data Scientist — ML feature store input
# ============================================================
#
# This mart answers: "Which stocks are most volatile, which
# direction do they trend, and what does news sentiment tell
# us about how the market perceives them?"
#
# Unlike SQL marts, this model uses Snowpark DataFrames.
# It receives a dbt session and must return a Snowpark DataFrame.
# dbt materializes the returned DataFrame as a table.
#
# COLUMNS TO BUILD:
#
#   Key:
#     SYMBOL
#
#   Trading activity:
#     TRADING_DAYS          — count of days in your dataset
#     FIRST_TRADE_DATE      — earliest date for this symbol
#     LAST_TRADE_DATE       — latest date for this symbol
#
#   Price range:
#     PERIOD_HIGH           — highest HIGH across all history
#     PERIOD_LOW            — lowest LOW across all history
#     AVG_CLOSE             — average closing price
#
#   Volume:
#     AVG_DAILY_VOLUME      — average daily volume
#     TOTAL_VOLUME          — total volume across all history
#
#   Statistical features (what makes this a DS mart):
#     AVG_DAILY_RANGE       — average intraday range (HIGH - LOW)
#     RETURN_VOLATILITY     — standard deviation of daily return %
#                             higher = more unpredictable stock
#     AVG_DAILY_RETURN_PCT  — average daily return %
#
#   Direction counts:
#     UP_DAYS               — days where DAILY_CHANGE > 0
#     DOWN_DAYS             — days where DAILY_CHANGE < 0
#
#   Sentiment (Cortex AI):
#     SENTIMENT_SCORE       — average news sentiment for this symbol
#                             computed by SNOWFLAKE.CORTEX.SENTIMENT()
#                             on aggregated headlines from dim_news
#                             range: -1 (negative) to 1 (positive)
#
# SNOWPARK HINT:
#   Reference warehouse models with dbt.ref() — the Python equivalent of
#   the ref() function you use in SQL models. (Jinja tag syntax is NOT
#   allowed anywhere in a Python model, even in comments — use dbt.ref().)
#
#     stocks_df = dbt.ref('fct_daily_stocks')
#
#   Use .groupBy('SYMBOL').agg(...) to compute per-symbol stats.
#   Import aggregation functions from snowflake.snowpark.functions.
#
# CORTEX HINT:
#   SNOWFLAKE.CORTEX.SENTIMENT() is a SQL function. You can call
#   it from Python using session.sql() — Python and SQL work
#   together inside Snowflake. Aggregate dim_news headlines to
#   SYMBOL grain first, then apply the sentiment function.
#
# ============================================================

from snowflake.snowpark.functions import col, avg, stddev, count, round as round_
from snowflake.snowpark.functions import max as max_, min as min_
from snowflake.snowpark.functions import sum as sum_, when, lit


def model(dbt, session):
    dbt.config(materialized="table")

    # 1. Reference warehouse models
    stocks = dbt.ref("fct_daily_stocks")
    news = dbt.ref("dim_news")

    # 2. Per-symbol statistical features
    stats = stocks.group_by("SYMBOL").agg(
        count(lit(1)).alias("TRADING_DAYS"),
        min_("TRADE_DATE").alias("FIRST_TRADE_DATE"),
        max_("TRADE_DATE").alias("LAST_TRADE_DATE"),
        max_("HIGH").alias("PERIOD_HIGH"),
        min_("LOW").alias("PERIOD_LOW"),
        round_(avg("CLOSE"), 4).alias("AVG_CLOSE"),
        round_(avg("VOLUME"), 0).alias("AVG_DAILY_VOLUME"),
        sum_("VOLUME").alias("TOTAL_VOLUME"),
        round_(avg("DAILY_RANGE"), 4).alias("AVG_DAILY_RANGE"),
        round_(stddev("PCT_CHANGE"), 4).alias("RETURN_VOLATILITY"),
        round_(avg("PCT_CHANGE"), 4).alias("AVG_DAILY_RETURN_PCT"),
        sum_(when(col("DAILY_CHANGE") > 0, 1).otherwise(0)).alias("UP_DAYS"),
        sum_(when(col("DAILY_CHANGE") < 0, 1).otherwise(0)).alias("DOWN_DAYS"),
    )

    # 3. Cortex sentiment on aggregated headlines (SQL inside Python)
    news.create_or_replace_temp_view("DIM_NEWS_TMP")
    sentiment = session.sql("""
        WITH news_by_day AS (
            SELECT SYMBOL, DATE_KEY,
                   LISTAGG(HEADLINE, '. ') WITHIN GROUP (ORDER BY PUBLISHED_AT) AS HEADLINES
            FROM DIM_NEWS_TMP
            WHERE HEADLINE IS NOT NULL
            GROUP BY SYMBOL, DATE_KEY
        )
        SELECT SYMBOL,
               ROUND(AVG(SNOWFLAKE.CORTEX.SENTIMENT(LEFT(HEADLINES, 8000))), 4) AS SENTIMENT_SCORE
        FROM news_by_day
        GROUP BY SYMBOL
    """)

    # 4. One row per symbol; symbols with no news get NULL sentiment
    return stats.join(sentiment, on="SYMBOL", how="left")


# This part is user provided model code
# you will need to copy the next section to run the code
# COMMAND ----------
# this part is dbt logic for get ref work, do not modify

def ref(*args, **kwargs):
    refs = {"dim_news": "PROJECT_DB.MODELED.dim_news_BHATTARAI_A", "fct_daily_stocks": "PROJECT_DB.MODELED.fct_daily_stocks_BHATTARAI_A"}
    key = '.'.join(args)
    version = kwargs.get("v") or kwargs.get("version")
    if version:
        key += f".v{version}"
    dbt_load_df_function = kwargs.get("dbt_load_df_function")
    return dbt_load_df_function(refs[key])


def source(*args, dbt_load_df_function):
    sources = {}
    key = '.'.join(args)
    return dbt_load_df_function(sources[key])


config_dict = {}


class config:
    def __init__(self, *args, **kwargs):
        pass

    @staticmethod
    def get(key, default=None):
        return config_dict.get(key, default)

class this:
    """dbt.this() or dbt.this.identifier"""
    database = "PROJECT_DB"
    schema = "MODELED"
    identifier = "market_volatility_metrics_BHATTARAI_A"
    
    def __repr__(self):
        return 'PROJECT_DB.MODELED.market_volatility_metrics_BHATTARAI_A'


class dbtObj:
    def __init__(self, load_df_function) -> None:
        self.source = lambda *args: source(*args, dbt_load_df_function=load_df_function)
        self.ref = lambda *args, **kwargs: ref(*args, **kwargs, dbt_load_df_function=load_df_function)
        self.config = config
        self.this = this()
        self.is_incremental = False

# COMMAND ----------



def materialize(session, df, target_relation):
    # make sure pandas exists
    import importlib.util
    package_name = 'pandas'
    if importlib.util.find_spec(package_name):
        import pandas
        if isinstance(df, pandas.core.frame.DataFrame):
          session.use_database(target_relation.database)
          session.use_schema(target_relation.schema)
          # session.write_pandas does not have overwrite function
          df = session.createDataFrame(df)
    
    df.write.mode("overwrite").save_as_table('PROJECT_DB.MODELED.market_volatility_metrics_BHATTARAI_A', table_type='transient')

def main(session):
    dbt = dbtObj(session.table)
    df = model(dbt, session)
    materialize(session, df, dbt.this)
    return "OK"

  