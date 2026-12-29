import streamlit as st


LANDING_CSS = """
<style>
body:has(.st-key-rd-landing),
body:has(.st-key-rd-landing) [data-testid="stAppViewContainer"],
body:has(.st-key-rd-landing) [data-testid="stMain"] {
    background: #FFFFFF;
}
body:has(.st-key-rd-landing) [data-testid="stHeader"],
body:has(.st-key-rd-landing) [data-testid="stSidebar"] {
    display: none;
}
body:has(.st-key-rd-landing) [data-testid="stMainBlockContainer"] {
    max-width: 100%;
    padding-top: 0;
}
.st-key-rd-landing,
.st-key-rd-landing * {
    box-sizing: border-box;
}
.st-key-rd-landing {
    width: 100%;
    max-width: 1080px;
    margin: 0 auto;
    padding: 0 40px 48px;
    background: #FFFFFF;
    color: #2A2440;
    font-family: inherit;
}
.st-key-rd-landing p {
    color: #5F5878;
    font-size: 17px;
    line-height: 1.6;
}
.st-key-rd-landing h1,
.st-key-rd-landing h2,
.st-key-rd-landing h3 {
    color: #2A2440;
    font-family: "Source Serif Pro", "Source Serif 4", Georgia, serif;
    font-weight: 600;
    letter-spacing: -0.025em;
}
.st-key-rd-landing .rd-header {
    display: flex;
    align-items: center;
    min-height: 72px;
    border-bottom: 1px solid #E4DBF7;
}
.st-key-rd-landing .rd-wordmark {
    color: #2A2440;
    font-size: 19px;
    font-weight: 700;
    letter-spacing: -0.02em;
}
.st-key-rd-landing .rd-hero-copy {
    padding: 48px 0 32px;
}
.st-key-rd-landing .rd-hero-copy h1 {
    max-width: 12ch;
    margin: 0 0 24px;
    font-size: 56px;
    line-height: 1.06;
}
.st-key-rd-landing .rd-hero-copy p {
    max-width: 52ch;
    margin: 0 0 32px;
}
.st-key-rd-landing .rd-example {
    margin: 40px 0 24px;
    padding: 24px;
    border: 1px solid #E4DBF7;
    border-radius: 12px;
    background: #F7F4FD;
}
.st-key-rd-landing .rd-example-label {
    margin: 0 0 24px;
    color: #5F5878;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
}
.st-key-rd-landing .rd-chat-line {
    margin: 0 0 16px;
    padding: 16px;
    border: 1px solid #E4DBF7;
    border-radius: 8px;
    background: #FFFFFF;
}
.st-key-rd-landing .rd-customer-line {
    border-left: 3px solid #B8A5E3;
}
.st-key-rd-landing .rd-chat-line p {
    margin: 0;
    color: #2A2440;
    font-size: 17px;
    line-height: 1.55;
}
.st-key-rd-landing .rd-chat-line .rd-speaker {
    margin-bottom: 8px;
    color: #5F5878;
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.st-key-rd-landing .rd-rule-note {
    margin: 8px 0 0;
    color: #5F5878;
    font-size: 13px;
}
.st-key-rd-landing h2 {
    margin: 0 0 32px;
    font-size: 34px;
    line-height: 1.15;
}
.st-key-rd-landing .rd-section {
    margin: 88px 0;
}
.st-key-rd-landing .rd-process-section {
    padding: 40px 32px;
    border-radius: 12px;
    background: #F7F4FD;
}
.st-key-rd-landing .rd-process-row {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 32px;
}
.st-key-rd-landing .rd-process-step {
    position: relative;
    min-height: 96px;
    padding-right: 24px;
}
.st-key-rd-landing .rd-process-step:not(:last-child)::after {
    position: absolute;
    top: 8px;
    right: -16px;
    width: 32px;
    border-top: 1px solid #B8A5E3;
    content: "";
}
.st-key-rd-landing .rd-step-number {
    display: block;
    margin-bottom: 12px;
    color: #5F5878;
    font-size: 13px;
    font-weight: 600;
}
.st-key-rd-landing .rd-process-step h3 {
    margin: 0 0 8px;
    font-family: inherit;
    font-size: 17px;
    font-weight: 700;
    letter-spacing: 0;
}
.st-key-rd-landing .rd-process-step p {
    max-width: 28ch;
    margin: 0;
    font-size: 17px;
}
.st-key-rd-landing .rd-question-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    column-gap: 56px;
}
.st-key-rd-landing .rd-question-item {
    padding: 24px 0;
    border-top: 1px solid #E4DBF7;
}
.st-key-rd-landing .rd-question-item h3 {
    margin: 0 0 4px;
    font-family: inherit;
    font-size: 16px;
    font-weight: 700;
    letter-spacing: 0;
}
.st-key-rd-landing .rd-question-item p {
    margin: 0;
    font-size: 17px;
}
.st-key-rd-landing .rd-progress-note {
    margin: -16px 0 24px;
    color: #5F5878;
    font-size: 15px;
}
.st-key-rd-landing .rd-progress-row {
    display: flex;
    flex-wrap: wrap;
    gap: 12px 40px;
    padding: 16px 0;
    border-top: 1px solid #E4DBF7;
    border-bottom: 1px solid #E4DBF7;
}
.st-key-rd-landing .rd-progress-item {
    color: #5F5878;
    font-size: 17px;
    line-height: 1.5;
}
.st-key-rd-landing .rd-final-cta {
    margin: 32px 0 88px;
}
.st-key-rd-landing .rd-footer {
    display: grid;
    grid-template-columns: 1.2fr 0.8fr;
    gap: 24px;
    padding-top: 24px;
    border-top: 1px solid #E4DBF7;
}
.st-key-rd-landing .rd-footer p {
    max-width: 56ch;
    margin: 0;
    font-size: 14px;
}
.st-key-rd-landing [data-testid="stButton"] > button {
    min-height: 48px;
    padding: 0 22px;
    border: 1px solid #5B4691;
    border-radius: 8px;
    background: #5B4691;
    color: #FFFFFF !important;
    font-size: 16px;
    font-weight: 600;
    transition: background-color 150ms ease;
}
.st-key-rd-landing [data-testid="stButton"] > button:hover {
    border-color: #493776;
    background: #493776;
    color: #FFFFFF !important;
}
.st-key-rd-landing [data-testid="stButton"] > button * {
    color: #FFFFFF !important;
}
.st-key-rd-landing [data-testid="stButton"] > button:focus-visible {
    outline: 3px solid #B8A5E3;
    outline-offset: 3px;
}
@media (max-width: 760px) {
    .st-key-rd-landing {
        padding-right: 24px;
        padding-left: 24px;
    }
    .st-key-rd-landing [data-testid="stHorizontalBlock"] {
        flex-direction: column;
        gap: 8px;
    }
    .st-key-rd-landing [data-testid="column"] {
        width: 100% !important;
        flex: 1 1 100% !important;
    }
    .st-key-rd-landing .rd-hero-copy {
        padding-top: 40px;
    }
    .st-key-rd-landing .rd-hero-copy h1 {
        max-width: 14ch;
        font-size: 36px;
    }
    .st-key-rd-landing .rd-example {
        margin-top: 8px;
        padding: 24px;
    }
    .st-key-rd-landing .rd-section {
        margin: 56px 0;
    }
    .st-key-rd-landing .rd-process-section {
        padding: 32px 24px;
    }
    .st-key-rd-landing .rd-process-row {
        grid-template-columns: 1fr;
        gap: 24px;
    }
    .st-key-rd-landing .rd-process-step {
        min-height: auto;
        padding: 0 0 0 32px;
    }
    .st-key-rd-landing .rd-process-step:not(:last-child)::after {
        top: 16px;
        right: auto;
        left: 8px;
        width: 0;
        height: calc(100% + 16px);
        border-top: 0;
        border-left: 1px solid #B8A5E3;
    }
    .st-key-rd-landing .rd-step-number {
        margin-bottom: 8px;
    }
    .st-key-rd-landing .rd-question-grid {
        grid-template-columns: 1fr;
    }
    .st-key-rd-landing .rd-progress-row {
        display: grid;
        gap: 12px;
    }
    .st-key-rd-landing .rd-final-cta {
        margin: 24px 0 56px;
    }
    .st-key-rd-landing .rd-footer {
        grid-template-columns: 1fr;
    }
}
</style>
"""


def render_landing(on_start):
    with st.container(key="rd-landing"):
        st.markdown(LANDING_CSS, unsafe_allow_html=True)
        st.markdown(
            """
            <header class="rd-header">
                <div class="rd-wordmark">ResolveDesk</div>
            </header>
            """,
            unsafe_allow_html=True,
        )

        hero, example = st.columns([1.05, 0.95], gap="large")
        with hero:
            st.markdown(
                """
                <section class="rd-hero-copy">
                    <h1>Support that checks the rules before it answers.</h1>
                    <p>ResolveDesk is an AI assistant for an online toy shop. It reads the
                    shop's policies, shows which ones it checked, and says so when it
                    doesn't know.</p>
                </section>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Start a conversation", key="rd-start-hero"):
                on_start()

        with example:
            st.markdown(
                """
                <section class="rd-example" aria-label="Example conversation">
                    <p class="rd-example-label">Example conversation</p>
                    <div class="rd-chat-line rd-customer-line">
                        <p class="rd-speaker">Customer</p>
                        <p>My toy arrived broken. Can I get a refund?</p>
                    </div>
                    <div class="rd-chat-line">
                        <p class="rd-speaker">Assistant</p>
                        <p>Sorry about that. Broken toys can be refunded within 7 days
                        of delivery. A manager must approve every refund.</p>
                        <div class="rd-rule-note">Rule checked: Refunds</div>
                    </div>
                </section>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            """
            <section class="rd-section rd-process-section">
                <h2>How an answer is made</h2>
                <div class="rd-process-row">
                    <div class="rd-process-step">
                        <span class="rd-step-number">01</span>
                        <h3>Sort</h3>
                        <p>Works out what you need.</p>
                    </div>
                    <div class="rd-process-step">
                        <span class="rd-step-number">02</span>
                        <h3>Look up</h3>
                        <p>Finds the closest shop rules.</p>
                    </div>
                    <div class="rd-process-step">
                        <span class="rd-step-number">03</span>
                        <h3>Answer</h3>
                        <p>Replies using only those rules.</p>
                    </div>
                </div>
            </section>

            <section class="rd-section">
                <h2>What you can ask</h2>
                <div class="rd-question-grid">
                    <div class="rd-question-item">
                        <h3>Delivery</h3>
                        <p>How much is delivery?</p>
                    </div>
                    <div class="rd-question-item">
                        <h3>Exchanges</h3>
                        <p>Can I exchange a toy?</p>
                    </div>
                    <div class="rd-question-item">
                        <h3>Refund rules</h3>
                        <p>How long do I have to ask for a refund?</p>
                    </div>
                    <div class="rd-question-item">
                        <h3>Payment</h3>
                        <p>Can I pay with UPI?</p>
                    </div>
                </div>
            </section>

            <section class="rd-section">
                <h2>In progress</h2>
                <p class="rd-progress-note">Not available yet</p>
                <div class="rd-progress-row">
                    <div class="rd-progress-item">Order tracking</div>
                    <div class="rd-progress-item">Manager-approved refunds</div>
                    <div class="rd-progress-item">Handoff to a person</div>
                </div>
            </section>
            """,
            unsafe_allow_html=True,
        )
        st.markdown('<div class="rd-final-cta"></div>', unsafe_allow_html=True)
        if st.button("Start a conversation", key="rd-start-footer"):
            on_start()

        st.markdown(
            """
            <footer class="rd-footer">
                <p>A portfolio project. The shop is fictional, so please don't enter
                real personal details.</p>
                <p>Built with LangGraph, LangChain, Groq and Streamlit.</p>
            </footer>
            """,
            unsafe_allow_html=True,
        )
