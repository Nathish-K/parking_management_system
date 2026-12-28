import logging
from html import escape

import streamlit as st
from mysql.connector import Error

from db_connection import DatabaseConfigurationError


logger = logging.getLogger(__name__)


def render_page_header(title, subtitle):
    st.title(title)
    st.markdown(
        '<p class="page-subtitle">{}</p>'.format(escape(subtitle)),
        unsafe_allow_html=True,
    )


def report_database_error(context, error):
    logger.exception("%s", context)
    if isinstance(error, DatabaseConfigurationError):
        st.error(str(error))
    elif isinstance(error, Error):
        st.error("Database operation failed. Confirm MySQL is available; details are logged.")
    else:
        raise error
