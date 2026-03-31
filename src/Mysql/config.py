TORTOISE_ORM = {
    "connections": {
        # PostgreSQL
        # "default": "postgres://user:password@localhost:5432/mydb"

        # MySQL
        "default": "mysql://root:123456@localhost:3306/back"

        # SQLite（开发方便）
        # "default": "sqlite://db.sqlite3"
    },
    "apps": {
        "models": {
            "models": ["src.Mysql.userSql",
                       "src.Mysql.questionSql",
                       "src.Mysql.recordSql",
                       "src.Mysql.UserFavoriteQuestion",
                       "src.Mysql.UserAnswerRecord",
                       "src.Mysql.chatModelSql",
                       "src.Mysql.interviewRecordSql",
                       "src.Mysql.interviewScoreSql",
                       "src.Mysql.resumeSql",
                       "src.Mysql.resumeTemplateSql",
                       "src.Mysql.activityLogSql",
                       "src.Mysql.assessmentSql",
                       "src.Mysql.commentSql",
                       "src.Mysql.commentLikeSql",
                       "src.Mysql.messageSql",
                       "src.Mysql.roomSql",
                       "src.Mysql.difySql",
                       "src.Mysql.postSql",
                       "src.Mysql.interviewScheduleSql",
                       "src.Mysql.interviewHistorySql",
                       "src.Mysql.enterpriseSql"
                       #"aerich.models"
                       ],  # 如果未来要用迁移工具 Aerich
            "default_connection": "default",
        }
    }
}
