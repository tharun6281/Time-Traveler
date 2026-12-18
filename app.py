import html
import json
import os
import re
import sqlite3
from pathlib import Path

import streamlit as st

from auth import authenticate_user, register_user
from backend import answer_question, load_corpus, start_session
from db import DEFAULT_DB_PATH, get_messages, get_session, initialize_database


st.set_page_config(
    page_title="Time Traveler",
    page_icon=":material/history_edu:",
    layout="centered",
)

APP_CSS = """
<style>
::selection {
    background: rgba(124, 58, 237, 0.25);
}

@keyframes tt-fade-in {
    from {
        opacity: 0;
        transform: translateY(6px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

.tt-hero {
    position: relative;
    overflow: hidden;
    padding: 1.7rem 1.75rem 1.5rem;
    margin: 0.25rem 0 1.25rem;
    border-radius: 20px;
    border: 1px solid rgba(124, 58, 237, 0.34);
    background: linear-gradient(
        135deg,
        rgba(124, 58, 237, 0.16) 0%,
        rgba(14, 165, 233, 0.13) 48%,
        rgba(236, 72, 153, 0.12) 100%
    );
    box-shadow: 0 12px 30px rgba(76, 29, 149, 0.10);
    animation: tt-fade-in 260ms ease-out;
}

.tt-hero::before {
    content: "";
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 5px;
    background: linear-gradient(
        90deg,
        #7c3aed 0%,
        #0284c7 33%,
        #10b981 66%,
        #f59e0b 100%
    );
}

.tt-eyebrow {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.11em;
    text-transform: uppercase;
    padding: 0.24rem 0.72rem;
    border-radius: 999px;
    color: #ffffff;
    background: linear-gradient(90deg, #6d28d9, #0284c7);
    box-shadow: 0 3px 10px rgba(109, 40, 217, 0.25);
    margin-bottom: 0.7rem;
}

.tt-hero h1 {
    margin: 0 0 0.4rem;
    font-size: clamp(1.9rem, 3.5vw, 2.4rem);
    line-height: 1.15;
    letter-spacing: -0.02em;
    background: linear-gradient(90deg, #5b21b6 0%, #0369a1 55%, #be185d 100%);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}

.tt-hero p {
    margin: 0;
    font-size: 0.98rem;
    line-height: 1.55;
    opacity: 0.9;
}

.tt-period-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0.85rem;
    margin: 0.5rem 0 1rem;
}

.tt-period-card {
    position: relative;
    overflow: hidden;
    padding: 0.95rem 1.05rem;
    border-radius: 15px;
    border: 1px solid rgba(124, 58, 237, 0.28);
    background: rgba(124, 58, 237, 0.06);
    transition: transform 160ms ease, border-color 160ms ease, box-shadow 160ms ease;
}

.tt-period-card-apollo {
    border-color: rgba(2, 132, 199, 0.36);
    background: linear-gradient(
        135deg,
        rgba(2, 132, 199, 0.14) 0%,
        rgba(99, 102, 241, 0.10) 100%
    );
}

.tt-period-card-1776 {
    border-color: rgba(217, 119, 6, 0.38);
    background: linear-gradient(
        135deg,
        rgba(245, 158, 11, 0.14) 0%,
        rgba(225, 29, 72, 0.10) 100%
    );
}

.tt-period-card-future {
    border-color: rgba(16, 185, 129, 0.40);
    background: linear-gradient(
        135deg,
        rgba(16, 185, 129, 0.14) 0%,
        rgba(124, 58, 237, 0.11) 100%
    );
}

.tt-period-card-modern {
    border-color: rgba(236, 72, 153, 0.38);
    background: linear-gradient(
        135deg,
        rgba(236, 72, 153, 0.13) 0%,
        rgba(79, 70, 229, 0.12) 100%
    );
}

.tt-period-card-industrial {
    border-color: rgba(234, 88, 12, 0.38);
    background: linear-gradient(
        135deg,
        rgba(234, 88, 12, 0.13) 0%,
        rgba(14, 116, 144, 0.11) 100%
    );
}

.tt-period-card-ancient {
    border-color: rgba(202, 138, 4, 0.42);
    background: linear-gradient(
        135deg,
        rgba(234, 179, 8, 0.16) 0%,
        rgba(13, 148, 136, 0.11) 100%
    );
}

.tt-period-card-india-2050 {
    border-color: rgba(249, 115, 22, 0.40);
    background: linear-gradient(
        135deg,
        rgba(249, 115, 22, 0.14) 0%,
        rgba(22, 163, 74, 0.11) 100%
    );
}

.tt-period-card-india-2100 {
    border-color: rgba(6, 182, 212, 0.42);
    background: linear-gradient(
        135deg,
        rgba(6, 182, 212, 0.14) 0%,
        rgba(59, 130, 246, 0.12) 100%
    );
}

.tt-period-card-india-2200 {
    border-color: rgba(168, 85, 247, 0.42);
    background: linear-gradient(
        135deg,
        rgba(168, 85, 247, 0.14) 0%,
        rgba(236, 72, 153, 0.12) 100%
    );
}

.tt-period-card-tirumala {
    border-color: rgba(245, 158, 11, 0.44);
    background: linear-gradient(
        135deg,
        rgba(245, 158, 11, 0.16) 0%,
        rgba(180, 83, 9, 0.12) 55%,
        rgba(225, 29, 72, 0.08) 100%
    );
}

.tt-period-card-ayodhya {
    border-color: rgba(245, 158, 11, 0.42);
    background: linear-gradient(135deg, rgba(251, 191, 36, 0.16) 0%, rgba(234, 88, 12, 0.12) 100%);
}

.tt-period-card-mithila {
    border-color: rgba(236, 72, 153, 0.38);
    background: linear-gradient(135deg, rgba(244, 114, 182, 0.14) 0%, rgba(16, 185, 129, 0.11) 100%);
}

.tt-period-card-chitrakoot {
    border-color: rgba(22, 163, 74, 0.40);
    background: linear-gradient(135deg, rgba(34, 197, 94, 0.14) 0%, rgba(13, 148, 136, 0.12) 100%);
}

.tt-period-card-panchavati {
    border-color: rgba(217, 119, 6, 0.40);
    background: linear-gradient(135deg, rgba(217, 119, 6, 0.14) 0%, rgba(101, 163, 13, 0.11) 100%);
}

.tt-period-card-kishkindha {
    border-color: rgba(79, 70, 229, 0.38);
    background: linear-gradient(135deg, rgba(99, 102, 241, 0.14) 0%, rgba(14, 165, 233, 0.12) 100%);
}

.tt-period-card-rameswaram {
    border-color: rgba(6, 182, 212, 0.42);
    background: linear-gradient(135deg, rgba(6, 182, 212, 0.16) 0%, rgba(37, 99, 235, 0.11) 100%);
}

.tt-period-card-lanka {
    border-color: rgba(225, 29, 72, 0.40);
    background: linear-gradient(135deg, rgba(225, 29, 72, 0.13) 0%, rgba(147, 51, 234, 0.12) 100%);
}

.tt-period-card-pattabhishekam {
    border-color: rgba(192, 38, 211, 0.40);
    background: linear-gradient(135deg, rgba(245, 158, 11, 0.15) 0%, rgba(192, 38, 211, 0.12) 100%);
}

.tt-period-card-freedom {
    border-color: rgba(234, 88, 12, 0.42);
    background: linear-gradient(135deg, rgba(249, 115, 22, 0.15) 0%, rgba(220, 38, 38, 0.11) 100%);
}

.tt-period-card-independence {
    border-color: rgba(22, 163, 74, 0.42);
    background: linear-gradient(135deg, rgba(249, 115, 22, 0.11) 0%, rgba(22, 163, 74, 0.14) 55%, rgba(37, 99, 235, 0.10) 100%);
}

@media (hover: hover) {
    .tt-period-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(76, 29, 149, 0.12);
    }
}

.tt-period-era {
    display: inline-block;
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.16rem 0.58rem;
    border-radius: 999px;
    margin-bottom: 0.45rem;
    color: #ffffff;
    background: #6d28d9;
}

.tt-period-card-apollo .tt-period-era {
    background: linear-gradient(90deg, #0284c7, #4f46e5);
}

.tt-period-card-1776 .tt-period-era {
    background: linear-gradient(90deg, #d97706, #e11d48);
}

.tt-period-card-future .tt-period-era {
    background: linear-gradient(90deg, #059669, #7c3aed);
}

.tt-period-card-modern .tt-period-era {
    background: linear-gradient(90deg, #db2777, #4f46e5);
}

.tt-period-card-industrial .tt-period-era {
    background: linear-gradient(90deg, #ea580c, #0e7490);
}

.tt-period-card-ancient .tt-period-era {
    background: linear-gradient(90deg, #b45309, #0d9488);
}

.tt-period-card-india-2050 .tt-period-era {
    background: linear-gradient(90deg, #ea580c, #16a34a);
}

.tt-period-card-india-2100 .tt-period-era {
    background: linear-gradient(90deg, #0891b2, #2563eb);
}

.tt-period-card-india-2200 .tt-period-era {
    background: linear-gradient(90deg, #9333ea, #db2777);
}

.tt-period-card-tirumala .tt-period-era {
    background: linear-gradient(90deg, #d97706, #b91c1c);
}

.tt-period-card-ayodhya .tt-period-era {
    background: linear-gradient(90deg, #d97706, #ea580c);
}

.tt-period-card-mithila .tt-period-era {
    background: linear-gradient(90deg, #db2777, #059669);
}

.tt-period-card-chitrakoot .tt-period-era {
    background: linear-gradient(90deg, #16a34a, #0d9488);
}

.tt-period-card-panchavati .tt-period-era {
    background: linear-gradient(90deg, #b45309, #65a30d);
}

.tt-period-card-kishkindha .tt-period-era {
    background: linear-gradient(90deg, #4f46e5, #0284c7);
}

.tt-period-card-rameswaram .tt-period-era {
    background: linear-gradient(90deg, #0891b2, #1d4ed8);
}

.tt-period-card-lanka .tt-period-era {
    background: linear-gradient(90deg, #e11d48, #7c3aed);
}

.tt-period-card-pattabhishekam .tt-period-era {
    background: linear-gradient(90deg, #d97706, #a21caf);
}

.tt-period-card-freedom .tt-period-era {
    background: linear-gradient(90deg, #ea580c, #dc2626);
}

.tt-period-card-independence .tt-period-era {
    background: linear-gradient(90deg, #ea580c, #16a34a, #2563eb);
}

.tt-topic-list {
    display: flex;
    flex-wrap: wrap;
    gap: 0.32rem;
    margin-top: 0.5rem;
}

.tt-topic-tag {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 600;
    padding: 0.12rem 0.5rem;
    border-radius: 999px;
    border: 1px solid rgba(16, 185, 129, 0.35);
    background: rgba(16, 185, 129, 0.12);
}

.tt-period-card-modern .tt-topic-tag {
    border-color: rgba(219, 39, 119, 0.34);
    background: rgba(236, 72, 153, 0.12);
}

.tt-period-card-industrial .tt-topic-tag {
    border-color: rgba(234, 88, 12, 0.35);
    background: rgba(234, 88, 12, 0.12);
}

.tt-period-card-ancient .tt-topic-tag {
    border-color: rgba(180, 83, 9, 0.36);
    background: rgba(217, 119, 6, 0.12);
}

.tt-period-card-india-2050 .tt-topic-tag {
    border-color: rgba(234, 88, 12, 0.36);
    background: rgba(249, 115, 22, 0.12);
}

.tt-period-card-india-2100 .tt-topic-tag {
    border-color: rgba(8, 145, 178, 0.36);
    background: rgba(6, 182, 212, 0.12);
}

.tt-period-card-india-2200 .tt-topic-tag {
    border-color: rgba(147, 51, 234, 0.36);
    background: rgba(168, 85, 247, 0.12);
}

.tt-period-card-tirumala .tt-topic-tag {
    border-color: rgba(217, 119, 6, 0.38);
    background: rgba(245, 158, 11, 0.14);
}

.tt-period-card-ayodhya .tt-topic-tag,
.tt-period-card-panchavati .tt-topic-tag {
    border-color: rgba(217, 119, 6, 0.36);
    background: rgba(245, 158, 11, 0.13);
}

.tt-period-card-mithila .tt-topic-tag,
.tt-period-card-pattabhishekam .tt-topic-tag {
    border-color: rgba(192, 38, 211, 0.34);
    background: rgba(232, 121, 249, 0.13);
}

.tt-period-card-chitrakoot .tt-topic-tag {
    border-color: rgba(22, 163, 74, 0.36);
    background: rgba(34, 197, 94, 0.13);
}

.tt-period-card-kishkindha .tt-topic-tag,
.tt-period-card-rameswaram .tt-topic-tag {
    border-color: rgba(2, 132, 199, 0.36);
    background: rgba(14, 165, 233, 0.13);
}

.tt-period-card-lanka .tt-topic-tag {
    border-color: rgba(225, 29, 72, 0.36);
    background: rgba(244, 63, 94, 0.12);
}

.tt-period-card-freedom .tt-topic-tag {
    border-color: rgba(234, 88, 12, 0.38);
    background: rgba(249, 115, 22, 0.13);
}

.tt-period-card-independence .tt-topic-tag {
    border-color: rgba(22, 163, 74, 0.38);
    background: rgba(34, 197, 94, 0.13);
}

.tt-period-name {
    font-weight: 700;
    font-size: 1.02rem;
    margin: 0 0 0.25rem;
}

.tt-period-desc {
    margin: 0;
    font-size: 0.86rem;
    line-height: 1.45;
    opacity: 0.88;
}

.tt-empty-state {
    padding: 1.1rem 1.2rem;
    margin: 0.4rem 0 0.9rem;
    border-radius: 15px;
    border: 1px dashed rgba(124, 58, 237, 0.45);
    background: linear-gradient(
        135deg,
        rgba(124, 58, 237, 0.07) 0%,
        rgba(14, 165, 233, 0.06) 100%
    );
    animation: tt-fade-in 240ms ease-out;
}

.tt-empty-title {
    font-weight: 700;
    font-size: 0.96rem;
    margin: 0 0 0.35rem;
}

.tt-empty-desc {
    margin: 0 0 0.65rem;
    font-size: 0.88rem;
    line-height: 1.45;
    opacity: 0.88;
}

.tt-prompt-list {
    display: flex;
    flex-wrap: wrap;
    gap: 0.45rem;
}

.tt-prompt-pill {
    display: inline-block;
    font-size: 0.8rem;
    font-weight: 500;
    padding: 0.26rem 0.72rem;
    border-radius: 999px;
    border: 1px solid rgba(124, 58, 237, 0.32);
    background: rgba(124, 58, 237, 0.11);
}

.tt-prompt-pill:nth-child(2n) {
    border-color: rgba(2, 132, 199, 0.34);
    background: rgba(14, 165, 233, 0.12);
}

.tt-prompt-pill:nth-child(3n) {
    border-color: rgba(16, 185, 129, 0.36);
    background: rgba(16, 185, 129, 0.12);
}

.tt-session-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.5rem 0.9rem;
    padding: 0.7rem 1rem;
    margin: 0.4rem 0 0.9rem;
    border-radius: 13px;
    border: 1px solid rgba(16, 185, 129, 0.36);
    background: linear-gradient(
        90deg,
        rgba(16, 185, 129, 0.12) 0%,
        rgba(14, 165, 233, 0.10) 100%
    );
    font-size: 0.88rem;
}

.tt-session-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.48rem;
    font-weight: 700;
}

.tt-session-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    background: #10b981;
    box-shadow: 0 0 0 3px rgba(16, 185, 129, 0.28);
}

.tt-session-note {
    font-size: 0.82rem;
    font-weight: 600;
    padding: 0.14rem 0.55rem;
    border-radius: 999px;
    background: rgba(124, 58, 237, 0.12);
    border: 1px solid rgba(124, 58, 237, 0.26);
}

.tt-badge {
    display: inline-block;
    font-size: 0.72rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    padding: 0.22rem 0.68rem;
    border-radius: 999px;
    color: #ffffff;
    margin-bottom: 0.45rem;
}

.tt-badge-documented {
    background: linear-gradient(90deg, #0284c7, #2563eb);
}

.tt-badge-fiction {
    background: linear-gradient(90deg, #d97706, #ea580c);
}

.tt-badge-mixed {
    background: linear-gradient(90deg, #7c3aed, #db2777);
}

.tt-badge-refusal {
    background: linear-gradient(90deg, #dc2626, #be123c);
}

.tt-badge-timeline {
    background: linear-gradient(90deg, #059669, #0284c7);
}

.tt-timeline {
    position: relative;
    margin: 0.5rem 0 0.75rem 0.4rem;
    padding-left: 1.45rem;
    border-left: 3px solid transparent;
    border-image: linear-gradient(180deg, #10b981, #0284c7, #7c3aed) 1;
}

.tt-timeline-item {
    position: relative;
    padding: 0.75rem 1rem;
    margin-bottom: 0.85rem;
    border-radius: 13px;
    border: 1px solid rgba(2, 132, 199, 0.28);
    background: linear-gradient(
        135deg,
        rgba(16, 185, 129, 0.08) 0%,
        rgba(14, 165, 233, 0.08) 100%
    );
    animation: tt-fade-in 240ms ease-out;
}

.tt-timeline-item:last-child {
    margin-bottom: 0;
}

.tt-timeline-item::before {
    content: "";
    position: absolute;
    left: -1.92rem;
    top: 0.98rem;
    width: 11px;
    height: 11px;
    border-radius: 50%;
    background: linear-gradient(135deg, #10b981, #0284c7);
    border: 2px solid #ffffff;
    box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.4);
}

.tt-timeline-date {
    display: inline-block;
    font-size: 0.76rem;
    font-weight: 700;
    letter-spacing: 0.04em;
    padding: 0.16rem 0.58rem;
    border-radius: 999px;
    color: #ffffff;
    background: linear-gradient(90deg, #059669, #0284c7);
    margin-bottom: 0.38rem;
}

.tt-timeline-title {
    margin: 0 0 0.25rem;
    font-size: 0.98rem;
    font-weight: 700;
}

.tt-timeline-desc {
    margin: 0 0 0.45rem;
    font-size: 0.92rem;
    line-height: 1.5;
}

.tt-chip-row {
    display: flex;
    flex-wrap: wrap;
    gap: 0.35rem;
}

.tt-chip {
    display: inline-block;
    font-size: 0.75rem;
    font-weight: 600;
    padding: 0.14rem 0.55rem;
    border-radius: 999px;
    border: 1px solid rgba(124, 58, 237, 0.32);
    background: rgba(124, 58, 237, 0.11);
}

.tt-sources-header {
    font-size: 0.74rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    opacity: 0.8;
    margin: 0.6rem 0 0.25rem;
}

.tt-sources-grid {
    display: grid;
    gap: 0.55rem;
    margin-top: 0.25rem;
}

.tt-source-card {
    padding: 0.68rem 0.9rem;
    border-radius: 11px;
    border: 1px solid rgba(124, 58, 237, 0.25);
    border-left: 4px solid #7c3aed;
    background: linear-gradient(
        90deg,
        rgba(124, 58, 237, 0.09) 0%,
        rgba(2, 132, 199, 0.06) 100%
    );
}

.tt-source-title {
    font-weight: 700;
    font-size: 0.92rem;
    margin-bottom: 0.15rem;
}

.tt-source-citation {
    font-size: 0.84rem;
    line-height: 1.45;
    opacity: 0.88;
}

.tt-footer {
    margin-top: 1.35rem;
    padding: 0.85rem 1.05rem;
    border-radius: 13px;
    border: 1px solid rgba(124, 58, 237, 0.26);
    border-left: 4px solid #0284c7;
    background: linear-gradient(
        90deg,
        rgba(124, 58, 237, 0.06) 0%,
        rgba(14, 165, 233, 0.06) 100%
    );
    font-size: 0.82rem;
    line-height: 1.45;
    opacity: 0.88;
}

.st-key-period_card {
    border-radius: 16px;
    border-color: rgba(124, 58, 237, 0.28);
    box-shadow: 0 8px 22px rgba(76, 29, 149, 0.06);
}

.st-key-question_form {
    border-radius: 16px;
    border-color: rgba(2, 132, 199, 0.28);
    box-shadow: 0 8px 22px rgba(2, 132, 199, 0.06);
}

[class*="st-key-doc_card_"] {
    border-left: 4px solid #0284c7;
    background: rgba(14, 165, 233, 0.05);
    border-radius: 14px;
}

[class*="st-key-fiction_card_"] {
    border-left: 4px solid #ea580c;
    background: rgba(245, 158, 11, 0.08);
    border-radius: 14px;
}

[class*="st-key-mixed_card_"] {
    border-left: 4px solid #9333ea;
    background: linear-gradient(
        135deg,
        rgba(147, 51, 234, 0.06) 0%,
        rgba(236, 72, 153, 0.05) 100%
    );
    border-radius: 14px;
}

[class*="st-key-refusal_card_"] {
    border-left: 4px solid #e11d48;
    background: rgba(225, 29, 72, 0.06);
    border-radius: 14px;
}

[class*="st-key-user_card_"] {
    border-left: 4px solid #10b981;
    background: rgba(16, 185, 129, 0.06);
    border-radius: 14px;
}

.st-key-start_session_button button,
.st-key-send_question_button button {
    border-radius: 999px;
    font-weight: 600;
    transition: transform 160ms ease, box-shadow 160ms ease, filter 160ms ease;
}

.st-key-start_session_button button {
    border-color: #0284c7;
    color: #0369a1;
    background: rgba(14, 165, 233, 0.10);
}

.st-key-send_question_button button {
    background: linear-gradient(90deg, #5b21b6 0%, #0284c7 100%);
    border-color: #5b21b6;
    color: #ffffff;
}

@media (hover: hover) {
    .st-key-start_session_button button:hover,
    .st-key-send_question_button button:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(91, 33, 182, 0.28);
        filter: brightness(1.04);
    }
}

.st-key-start_session_button button:active,
.st-key-send_question_button button:active {
    transform: translateY(0);
}

.st-key-start_session_button button:focus-visible,
.st-key-send_question_button button:focus-visible,
.st-key-question_input textarea:focus-visible {
    outline: 3px solid #7c3aed;
    outline-offset: 3px;
}

.st-key-question_input textarea {
    border-radius: 14px;
    padding: 0.8rem 1rem;
    transition: border-color 160ms ease, box-shadow 160ms ease;
}

.tt-auth-card {
    padding: 1rem 1.15rem;
    margin: 0.4rem 0 0.8rem;
    border-radius: 14px;
    border: 1px solid rgba(124, 58, 237, 0.32);
    background: linear-gradient(
        135deg,
        rgba(124, 58, 237, 0.08) 0%,
        rgba(14, 165, 233, 0.08) 100%
    );
}

.tt-recovery-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(120px, 1fr));
    gap: 0.45rem;
    margin: 0.5rem 0 0.75rem;
}

.tt-recovery-code {
    font-family: "JetBrains Mono", monospace;
    font-size: 0.84rem;
    font-weight: 600;
    text-align: center;
    padding: 0.35rem 0.5rem;
    border-radius: 8px;
    border: 1px solid rgba(124, 58, 237, 0.32);
    background: rgba(124, 58, 237, 0.10);
}

@media (max-width: 640px) {
    .tt-hero {
        padding: 1.25rem 1.15rem 1.1rem;
    }

    .tt-timeline {
        padding-left: 1.15rem;
    }

    .tt-timeline-item::before {
        left: -1.58rem;
    }
}

@media (prefers-reduced-motion: reduce) {
    .tt-hero,
    .tt-empty-state,
    .tt-timeline-item {
        animation: none;
    }

    .tt-period-card,
    .st-key-start_session_button button,
    .st-key-send_question_button button,
    .st-key-question_input textarea {
        transition: none;
    }
}
</style>
"""


def _load_streamlit_secrets() -> None:
    try:
        secrets = st.secrets
    except Exception:
        return

    for key in ("GEMINI_API_KEY", "GEMINI_MODEL"):
        try:
            value = secrets.get(key)
        except Exception:
            continue
        if isinstance(value, str) and value.strip():
            os.environ.setdefault(key, value.strip())


SUPPORTED_PERIODS: tuple[str, ...] = (
    "Apollo 11",
    "1776",
    "Ancient Period",
    "Industrial Period",
    "Modern Historical Period",
    "Future Period",
    "India 2050",
    "India 2100",
    "India 2200",
    "Tirumala Venkateswara Temple",
    "Ayodhya Kingdom",
    "Mithila Kingdom",
    "Chitrakoot Forest",
    "Panchavati",
    "Kishkindha Kingdom",
    "Rameswaram and Ram Setu",
    "Lanka Kingdom",
    "Rama Pattabhishekam",
    "Indian Freedom Struggle",
    "Independence in 1947",
)

PERIOD_DESCRIPTIONS: dict[str, tuple[str, str, str]] = {
    "Apollo 11": (
        "July 1969 · Space History",
        "NASA mission overview covering the lunar landing in the Sea of Tranquility and crew return.",
        "tt-period-card-apollo",
    ),
    "1776": (
        "Summer 1776 · Founding Era",
        "National Archives history of the Declaration of Independence from drafting to parchment signing.",
        "tt-period-card-1776",
    ),
    "Ancient Period": (
        "3000 BCE – 500 CE",
        "Early river-valley civilizations, classical Athens, Rome, and South Asian empires.",
        "tt-period-card-ancient",
    ),
    "Industrial Period": (
        "1760 CE – 1900 CE",
        "Mechanized manufacturing, steam power, factory systems, and expanding railway networks.",
        "tt-period-card-industrial",
    ),
    "Modern Historical Period": (
        "1900 CE – 2000 CE",
        "Twentieth-century transformations across global conflict, decolonization, space, and computing.",
        "tt-period-card-modern",
    ),
    "Future Period": (
        "2000 CE onwards / Speculative",
        "Modern 2000 CE+ milestones and clearly labeled speculative future scenarios.",
        "tt-period-card-future",
    ),
    "India 2050": (
        "2050 CE · Speculative India",
        "Mid-century scenarios for smart cities, mobility, healthcare, clean power, and digital learning.",
        "tt-period-card-india-2050",
    ),
    "India 2100": (
        "2100 CE · Speculative India",
        "Turn-of-century visions for robotics, precision agriculture, space, industry, and education.",
        "tt-period-card-india-2100",
    ),
    "India 2200": (
        "2200 CE · Speculative India",
        "Far-future ecological cities, AI companions, off-world habitats, fusion energy, and human-machine partnership.",
        "tt-period-card-india-2200",
    ),
    "Tirumala Venkateswara Temple": (
        "Ancient – Modern · Heritage & Pilgrimage",
        "Ancient South Indian origins, medieval inscriptions, Vijayanagara royal patronage, and living pilgrimage traditions.",
        "tt-period-card-tirumala",
    ),
    "Ayodhya Kingdom": (
        "Ramayana Tradition · Opening Capital",
        "Birthplace of Lord Rama in tradition, King Dasharatha's reign, palace city, and Rama's childhood.",
        "tt-period-card-ayodhya",
    ),
    "Mithila Kingdom": (
        "Ramayana Tradition · Videha Court",
        "King Janaka, Goddess Sita, the Sita Swayamvara Shiva bow test, and Rama and Sita's marriage.",
        "tt-period-card-mithila",
    ),
    "Chitrakoot Forest": (
        "Ramayana Tradition · Early Exile",
        "Rama's exile, Lakshmana and Sita's devotion, simple forest life, and the meeting with Bharata.",
        "tt-period-card-chitrakoot",
    ),
    "Panchavati": (
        "Ramayana Tradition · Turning Point",
        "Forest dwelling on the Godavari, the Surpanakha and golden deer episodes, and Sita's abduction.",
        "tt-period-card-panchavati",
    ),
    "Kishkindha Kingdom": (
        "Ramayana Tradition · Vanara Alliance",
        "Hanuman's introduction, friendship with Sugriva, the Vanara kingdom, and the search for Sita.",
        "tt-period-card-kishkindha",
    ),
    "Rameswaram and Ram Setu": (
        "Ramayana Tradition · Southern Coast",
        "Preparation for Lanka, the Ram Setu stone causeway tradition, ocean crossing, and teamwork.",
        "tt-period-card-rameswaram",
    ),
    "Lanka Kingdom": (
        "Ramayana Tradition · Climax",
        "Ravana's golden island kingdom, Ashoka Vatika, Hanuman meeting Sita, and epic Lanka events.",
        "tt-period-card-lanka",
    ),
    "Rama Pattabhishekam": (
        "Ramayana Tradition · Coronation",
        "Return to Ayodhya, Rama's coronation, beginning of the Rama Rajya tradition, and victory celebration.",
        "tt-period-card-pattabhishekam",
    ),
    "Indian Freedom Struggle": (
        "1857–1947 CE",
        "From the Revolt of 1857 through the Non-Cooperation, Dandi March, and Quit India movements.",
        "tt-period-card-freedom",
    ),
    "Independence in 1947": (
        "1947–2000 CE",
        "Constitution of India (1950), Green Revolution, space research, 1991 economic reforms, and IT growth.",
        "tt-period-card-independence",
    ),
}

PERIOD_TOPICS: dict[str, tuple[str, ...]] = {
    "Ancient Period": (
        "Ancient Egypt",
        "Indus Valley Civilization",
        "Ancient Greece",
        "Roman Empire",
        "Maurya and Gupta Empires",
    ),
    "Industrial Period": (
        "Industrial Revolution",
        "Steam engines",
        "Factories",
        "Development of railways",
    ),
    "Modern Historical Period": (
        "World Wars",
        "Indian Independence (1947)",
        "Space exploration",
        "Computer revolution",
    ),
    "Future Period": (
        "Artificial intelligence",
        "Advanced robotics",
        "Future smart cities",
        "Space colonization",
        "Imagined future civilizations",
    ),
    "India 2050": (
        "AI-powered smart cities",
        "Autonomous transportation",
        "Advanced healthcare",
        "Renewable energy",
        "Digital education",
    ),
    "India 2100": (
        "Advanced robotics",
        "Smart agriculture",
        "Space exploration",
        "Automated industries",
        "Advanced education systems",
    ),
    "India 2200": (
        "Futuristic cities",
        "Advanced AI assistants",
        "Space settlements",
        "New energy technologies",
        "Human and machine collaboration",
    ),
    "Tirumala Venkateswara Temple": (
        "Ancient origins and medieval development",
        "Major Vijayanagara patronage",
        "Famous pilgrimage destination",
    ),
    "Ayodhya Kingdom": (
        "Birthplace of Lord Rama according to tradition",
        "King Dasharatha",
        "Royal palace and ancient city",
        "Rama's childhood",
    ),
    "Mithila Kingdom": (
        "King Janaka",
        "Goddess Sita",
        "Sita Swayamvara",
        "Rama and Sita's marriage",
    ),
    "Chitrakoot Forest": (
        "Rama's exile",
        "Lakshmana and Sita",
        "Forest life",
        "Meeting with Bharata",
    ),
    "Panchavati": (
        "Forest dwelling",
        "Surpanakha episode",
        "Golden deer episode",
        "Sita's abduction in the epic",
    ),
    "Kishkindha Kingdom": (
        "Hanuman's introduction",
        "Friendship with Sugriva",
        "Search for Sita",
        "Vanara kingdom",
    ),
    "Rameswaram and Ram Setu": (
        "Preparation for Lanka journey",
        "Ram Setu tradition",
        "Ocean crossing",
        "Devotion and teamwork",
    ),
    "Lanka Kingdom": (
        "Ravana's kingdom",
        "Ashoka Vatika",
        "Hanuman meeting Sita",
        "Lanka events in the epic",
    ),
    "Rama Pattabhishekam": (
        "Return to Ayodhya",
        "Rama's coronation",
        "Beginning of Rama Rajya tradition",
        "Celebration of victory",
    ),
    "Indian Freedom Struggle": (
        "Revolt of 1857",
        "Non-Cooperation Movement",
        "Dandi March",
        "Quit India Movement",
    ),
    "Independence in 1947": (
        "Constitution of India (1950)",
        "Green Revolution",
        "Space research",
        "Economic reforms (1991)",
        "Information technology growth",
    ),
}

SAMPLE_PROMPTS: dict[str, tuple[str, ...]] = {
    "Apollo 11": (
        "Where did Apollo 11 land?",
        "Create a timeline for Apollo 11",
    ),
    "1776": (
        "Who was on the Committee of Five?",
        "What happened on July 2, July 4, and August 2?",
    ),
    "Ancient Period": (
        "Compare the Indus Valley Civilization and Ancient Egypt",
        "What were the achievements of the Maurya and Gupta Empires?",
        "Create a timeline for Ancient Period",
    ),
    "Industrial Period": (
        "How did steam engines and factories transform production during the Industrial Revolution?",
        "How did the development of railways change travel and trade?",
        "Create a timeline for Industrial Period",
    ),
    "Modern Historical Period": (
        "What happened during Indian Independence in 1947?",
        "How did the computer revolution and space exploration develop in the 1900s?",
        "Create a timeline for Modern Historical Period",
    ),
    "Future Period": (
        "How have artificial intelligence and advanced robotics developed from 2000 CE onwards?",
        "Explore a speculative smart city or space colonization scenario",
        "Create a timeline for Future Period",
    ),
    "India 2050": (
        "How are AI-powered smart cities and autonomous transportation imagined in India 2050?",
        "Explore renewable energy, advanced healthcare, and digital education in India 2050",
        "Create a timeline for India 2050",
    ),
    "India 2100": (
        "How are smart agriculture and advanced robotics envisioned for India 2100?",
        "Explore space exploration, automated industries, and education systems in India 2100",
        "Create a timeline for India 2100",
    ),
    "India 2200": (
        "How are futuristic cities and space settlements imagined for India 2200?",
        "Explore new energy technologies and human and machine collaboration in India 2200",
        "Create a timeline for India 2200",
    ),
    "Tirumala Venkateswara Temple": (
        "What are the ancient origins and medieval development of Tirumala Venkateswara Temple?",
        "How did Vijayanagara rulers patronize Tirumala Venkateswara Temple?",
        "Create a timeline for Tirumala Venkateswara Temple",
    ),
    "Ayodhya Kingdom": (
        "What does tradition say about Ayodhya Kingdom as the birthplace of Lord Rama and King Dasharatha's rule?",
        "Describe Rama's childhood and the royal palace and ancient city of Ayodhya",
    ),
    "Mithila Kingdom": (
        "Tell me about King Janaka, Goddess Sita, and the Sita Swayamvara in Mithila Kingdom",
        "How was Rama and Sita's marriage celebrated in Mithila?",
    ),
    "Chitrakoot Forest": (
        "Why did Rama's exile begin, and how did Lakshmana and Sita live in Chitrakoot Forest?",
        "What happened during the meeting with Bharata at Chitrakoot?",
    ),
    "Panchavati": (
        "What happened during the Surpanakha episode and the golden deer episode in Panchavati?",
        "How does the epic describe Sita's abduction from Panchavati?",
    ),
    "Kishkindha Kingdom": (
        "Describe Hanuman's introduction and Rama's friendship with Sugriva in Kishkindha Kingdom",
        "How did the Vanara kingdom organize the search for Sita?",
    ),
    "Rameswaram and Ram Setu": (
        "How did Rama and the Vanaras prepare for the Lanka journey at Rameswaram?",
        "What does the Ram Setu tradition say about the ocean crossing, devotion, and teamwork?",
    ),
    "Lanka Kingdom": (
        "Describe Ravana's kingdom and Hanuman meeting Sita in Ashoka Vatika",
        "What are the main Lanka events in the epic?",
    ),
    "Rama Pattabhishekam": (
        "Describe the return to Ayodhya and Rama's coronation in Rama Pattabhishekam",
        "What does the Rama Rajya tradition mean in the epic?",
    ),
    "Indian Freedom Struggle": (
        "How did the Revolt of 1857, Non-Cooperation Movement, Dandi March, and Quit India Movement shape the Indian Freedom Struggle?",
        "Create a timeline for Indian Freedom Struggle",
    ),
    "Independence in 1947": (
        "Explain the Constitution of India (1950), Green Revolution, space research, 1991 economic reforms, and IT growth",
        "Create a timeline for Independence in 1947",
    ),
}

RESPONSE_BADGES: dict[str, tuple[str, str, str]] = {
    "documented_fact": ("doc_card", "tt-badge-documented", "Documented answer"),
    "fictional_dialogue": (
        "fiction_card",
        "tt-badge-fiction",
        "Fictional dialogue — not a historical quotation",
    ),
    "mixed": (
        "mixed_card",
        "tt-badge-mixed",
        "Documented answer & fictional dialogue",
    ),
    "none": ("refusal_card", "tt-badge-refusal", "Refusal"),
}


def _render_sources_html(sources: list[object]) -> str:
    cards: list[str] = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        title = source.get("title")
        citation = source.get("citation")
        if isinstance(title, str) and isinstance(citation, str):
            cards.append(
                "<div class='tt-source-card'>"
                f"<div class='tt-source-title'>{html.escape(title)}</div>"
                f"<div class='tt-source-citation'>{html.escape(citation)}</div>"
                "</div>"
            )
    if not cards:
        return ""
    return (
        "<div class='tt-sources-header'>Sources</div>"
        f"<div class='tt-sources-grid'>{''.join(cards)}</div>"
    )


def _render_timeline_html(timeline: list[object]) -> str:
    items: list[str] = []
    for event in timeline:
        if not isinstance(event, dict):
            continue
        date = str(event.get("date", ""))
        title = str(event.get("title", ""))
        description = str(event.get("description", ""))
        source_ids = event.get("source_ids")
        chips = ""
        if isinstance(source_ids, list) and source_ids:
            chip_spans = "".join(
                f"<span class='tt-chip'>{html.escape(str(source_id))}</span>"
                for source_id in source_ids
            )
            chips = f"<div class='tt-chip-row'>{chip_spans}</div>"
        items.append(
            "<div class='tt-timeline-item'>"
            f"<span class='tt-timeline-date'>{html.escape(date)}</span>"
            f"<div class='tt-timeline-title'>{html.escape(title)}</div>"
            f"<p class='tt-timeline-desc'>{html.escape(description)}</p>"
            f"{chips}"
            "</div>"
        )
    if not items:
        return ""
    return f"<div class='tt-timeline'>{''.join(items)}</div>"


def _render_period_cards_html() -> str:
    cards: list[str] = []
    for period in SUPPORTED_PERIODS:
        era, summary, variant_class = PERIOD_DESCRIPTIONS.get(
            period,
            ("Reviewed Collection", "Verified local historical notes.", ""),
        )
        topics = PERIOD_TOPICS.get(period, ())
        topics_html = ""
        if topics:
            tags = "".join(
                f"<span class='tt-topic-tag'>{html.escape(topic)}</span>"
                for topic in topics
            )
            topics_html = f"<div class='tt-topic-list'>{tags}</div>"
        cards.append(
            f"<div class='tt-period-card {variant_class}'>"
            f"<span class='tt-period-era'>{html.escape(era)}</span>"
            f"<div class='tt-period-name'>{html.escape(period)}</div>"
            f"<p class='tt-period-desc'>{html.escape(summary)}</p>"
            f"{topics_html}"
            "</div>"
        )
    return f"<div class='tt-period-grid'>{''.join(cards)}</div>"


def _render_empty_state_html(title: str, description: str, period: str | None) -> str:
    prompts_html = ""
    prompts = SAMPLE_PROMPTS.get(period or "", ())
    if prompts:
        pills = "".join(
            f"<span class='tt-prompt-pill'>{html.escape(prompt)}</span>"
            for prompt in prompts
        )
        prompts_html = f"<div class='tt-prompt-list'>{pills}</div>"
    return (
        "<div class='tt-empty-state'>"
        f"<div class='tt-empty-title'>{html.escape(title)}</div>"
        f"<p class='tt-empty-desc'>{html.escape(description)}</p>"
        f"{prompts_html}"
        "</div>"
    )


IMAGES_DIR = Path(__file__).with_name("assets") / "images"

SOURCE_IMAGES: dict[str, tuple[str, str, str]] = {
    "nasa-apollo-11-overview": (
        "apollo_11.jpg",
        "Educational illustration — Apollo 11 lunar module Eagle on the Sea of Tranquility.",
        "Illustration showing the Lunar Module Eagle landed on the Moon with an astronaut on the surface and Earth in the dark sky.",
    ),
    "nara-declaration-independence": (
        "declaration_1776.jpg",
        "Educational illustration — Drafting desk in Independence Hall, 1776.",
        "Illustration of an 18th-century wooden desk holding a parchment scroll, quill pen, inkwell, wax seal, and candle.",
    ),
    "ancient-period-overview": (
        "ancient_period.jpg",
        "Educational illustration — Landmarks of the Ancient Period (3000 BCE – 500 CE).",
        "Panoramic illustration combining Egyptian pyramids by the Nile, a Greek temple, Roman aqueduct arches, and an Ashokan pillar.",
    ),
    "industrial-period-overview": (
        "industrial_period.jpg",
        "Educational illustration — Steam locomotive, viaduct, and factories (1760 CE – 1900 CE).",
        "Illustration of a 19th-century steam locomotive crossing a stone viaduct near brick factory chimneys and ironworks.",
    ),
    "modern-historical-period-overview": (
        "modern_period.jpg",
        "Educational illustration — Spaceflight and computing in the 20th century.",
        "Illustration featuring an orbital satellite above Earth beside a classic desktop computer and radio signal tower.",
    ),
    "future-period-speculative-guide": (
        "future_period.png",
        "Speculative illustration — Smart cities and orbital habitats (2000 CE onwards).",
        "Illustration of a futuristic skyline with solar towers, vertical greenery, autonomous drones, and an orbital habitat.",
    ),
    "india-2050-speculative-overview": (
        "india_2050.jpg",
        "Speculative illustration — India 2050 smart city and clean transit.",
        "Illustration of a sunrise metropolitan skyline with elevated electric rail, solar towers, and autonomous street shuttles.",
    ),
    "india-2100-speculative-overview": (
        "india_2100.png",
        "Speculative illustration — India 2100 robotics, smart agriculture, and spaceflight.",
        "Illustration of terraced green farmlands with an irrigation drone, helper robot, and rising space launch vehicle.",
    ),
    "india-2200-speculative-overview": (
        "india_2200.png",
        "Speculative illustration — India 2200 eco-arcology domes and space settlement.",
        "Illustration of coastal geodesic domes linked by skyways beneath a starry sky and a distant orbital torus.",
    ),
    "tirumala-venkateswara-temple-overview": (
        "tirumala.png",
        "Educational illustration — Tirumala Venkateswara Temple across the seven hills.",
        "Illustration of ornate South Indian temple gopuram towers set atop mist-covered green hills at golden hour.",
    ),
    "ramayana-ayodhya-kingdom": (
        "ayodhya.png",
        "Traditional illustration — Ayodhya Kingdom along the Sarayu River.",
        "Illustration of sandstone palace domes and glowing oil lamps lining the steps of an ancient riverside city at dusk.",
    ),
    "ramayana-mithila-kingdom": (
        "mithila.png",
        "Traditional illustration — Sita Swayamvara assembly hall in Mithila Kingdom.",
        "Illustration of a garlanded royal courtyard pavilion displaying an ornate golden bow upon a ceremonial pedestal.",
    ),
    "ramayana-chitrakoot-forest": (
        "chitrakoot.png",
        "Traditional illustration — Chitrakoot Forest hermitage beside the river.",
        "Illustration of a peaceful thatched woodland cottage beside a winding river surrounded by hills and green trees.",
    ),
    "ramayana-panchavati": (
        "panchavati.png",
        "Traditional illustration — Panchavati banyan grove and golden deer.",
        "Illustration of five large banyan trees overlooking a river clearing where a golden deer stands in warm sunlight.",
    ),
    "ramayana-kishkindha-kingdom": (
        "kishkindha.png",
        "Traditional illustration — Kishkindha granite hills and Pampa Lake.",
        "Illustration of steep boulder cliffs rising behind a lotus-dotted mountain lake under dawn light.",
    ),
    "ramayana-rameswaram-ram-setu": (
        "rameswaram.png",
        "Traditional illustration — Rameswaram shore and Ram Setu stone causeway.",
        "Illustration of a stepping-stone causeway stretching across blue ocean waves toward a sunlit horizon.",
    ),
    "ramayana-lanka-kingdom": (
        "lanka.png",
        "Traditional illustration — Lanka island citadel and Ashoka Vatika grove.",
        "Illustration of golden-spired island ramparts rising above dark waves beside a green garden grove.",
    ),
    "ramayana-rama-pattabhishekam": (
        "rama_pattabhishekam.png",
        "Traditional illustration — Rama Pattabhishekam coronation in Ayodhya.",
        "Illustration of a golden royal throne canopy framed by ceremonial lamps and a radiant crown emblem.",
    ),
    "indian-freedom-struggle-1857-1947": (
        "indian_freedom_struggle.png",
        "Educational illustration — Indian Freedom Struggle (1857–1947 CE).",
        "Illustration pairing a deep-blue wheel emblem with a warm saffron coastal horizon representing mass civil movements.",
    ),
    "india-post-independence-1947-2000": (
        "independence_1947.png",
        "Educational illustration — Post-1947 constitutional republic and space research.",
        "Illustration featuring a central blue wheel, a parliamentary dome silhouette, and an ascending rocket across saffron, white, and green bands.",
    ),
}

SOURCE_GALLERY_EXTRAS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "nasa-apollo-11-overview": (
        (
            "apollo_11_launch.jpg",
            "Educational illustration — Saturn V rocket liftoff from Launch Complex 39A (1969).",
            "Illustration showing the towering white Saturn V rocket ascending on bright exhaust plumes above Launch Complex 39A against a blue sky.",
        ),
        (
            "apollo_11_astronaut.jpg",
            "Educational illustration — Apollo 11 lunar surface EVA and scientific experiments.",
            "Illustration of an Apollo 11 astronaut in a white A7L spacesuit beside bootprints and deployed surface instruments under a starry sky.",
        ),
    ),
    "nara-declaration-independence": (
        (
            "declaration_1776_hall.jpg",
            "Educational illustration — Independence Hall exterior in Philadelphia, 1776.",
            "Illustration of the red-brick Georgian facade and white steeple of Independence Hall above a sunlit Philadelphia cobblestone street.",
        ),
        (
            "declaration_1776_congress.jpg",
            "Educational illustration — Continental Congress delegates reviewing the 1776 draft.",
            "Illustration of 18th-century delegates gathered around green-draped tables in a Georgian assembly room reviewing parchment drafts.",
        ),
    ),
    "ancient-period-overview": (
        (
            "ancient_indus_greece.jpg",
            "Educational illustration — Indus Valley brick city and classical Greek hillside temple.",
            "Illustration pairing the terraced brick streets and Great Bath of Mohenjo-daro with a columned stone Greek temple on a sunlit hill.",
        ),
        (
            "tirumala.png",
            "Educational illustration — Ancient Indian temple heritage across sacred hills.",
            "Illustration of carved stone temple gopuram towers standing amid mist-covered green hills at sunrise.",
        ),
    ),
    "industrial-period-overview": (
        (
            "industrial_factory_hall.jpg",
            "Educational illustration — 19th-century textile mill with Watt steam engine and looms.",
            "Illustration inside a brick industrial hall showing a brass-and-iron beam steam engine driving overhead belts and rows of looms.",
        ),
        (
            "modern_period.jpg",
            "Educational illustration — From industrial engineering to 20th-century radio and computing.",
            "Illustration showing how early industrial engineering gave way to radio towers, satellites, and desktop computers.",
        ),
    ),
    "modern-historical-period-overview": (
        (
            "apollo_11.jpg",
            "Educational illustration — 1969 Apollo 11 lunar landing milestone.",
            "Illustration showing the Lunar Module Eagle on the Moon surface with an astronaut and distant Earth.",
        ),
        (
            "independence_1947.png",
            "Educational illustration — Mid-century constitutional nation-building and space research.",
            "Illustration uniting a parliamentary dome, a central blue wheel, and an ascending space rocket.",
        ),
    ),
    "future-period-speculative-guide": (
        (
            "india_2050.jpg",
            "Speculative illustration — Autonomous transit and solar urban skyline (2050).",
            "Illustration of an elevated electric rail network and sunlit renewable-powered city skyline.",
        ),
        (
            "india_2200.png",
            "Speculative illustration — Coastal eco-arcology domes and orbital habitats (2200).",
            "Illustration of geodesic coastal domes connected by skyways beneath an orbital habitat ring.",
        ),
    ),
    "india-2050-speculative-overview": (
        (
            "future_period.png",
            "Speculative illustration — Solar towers, vertical greenery, and autonomous drones.",
            "Illustration of a green smart skyline featuring vertical gardens, solar spires, and aerial transit drones.",
        ),
        (
            "india_2100.png",
            "Speculative illustration — Robotics, smart agriculture, and next-century spaceflight.",
            "Illustration depicting terraced farmlands assisted by an irrigation drone, helper robot, and ascending launch rocket.",
        ),
    ),
    "india-2100-speculative-overview": (
        (
            "india_2050.jpg",
            "Speculative illustration — Mid-century smart city foundation (2050).",
            "Illustration showing clean urban transit and solar architecture leading toward late-century automation.",
        ),
        (
            "india_2200.png",
            "Speculative illustration — Later eco-arcology domes and orbital settlements (2200).",
            "Illustration of interconnected coastal domes and distant orbital settlement habitats.",
        ),
    ),
    "india-2200-speculative-overview": (
        (
            "india_2100.png",
            "Speculative illustration — Automated robotics and launch infrastructure (2100).",
            "Illustration of robotic agricultural systems and an ascending orbital launch vehicle.",
        ),
        (
            "future_period.png",
            "Speculative illustration — Global future civilization and orbital habitat.",
            "Illustration of sustainable future towers beneath a glowing sky habitat.",
        ),
    ),
    "tirumala-venkateswara-temple-overview": (
        (
            "ancient_period.jpg",
            "Educational illustration — Monumental ancient stone architecture and heritage.",
            "Panoramic illustration highlighting ancient monumental stonework and carved pillars.",
        ),
        (
            "ayodhya.png",
            "Traditional illustration — Sacred Indian temple-city ghats and oil lamps.",
            "Illustration of sandstone temple domes and glowing lamps along steps beside a tranquil river.",
        ),
    ),
    "ramayana-ayodhya-kingdom": (
        (
            "mithila.png",
            "Traditional illustration — Mithila Kingdom royal pavilion and golden bow.",
            "Illustration of a flower-garlanded royal pavilion in Mithila centered on a ceremonial golden bow.",
        ),
        (
            "rama_pattabhishekam.png",
            "Traditional illustration — Coronation ceremony in Ayodhya after exile.",
            "Illustration of a golden royal throne canopy framed by ceremonial oil lamps and a radiant crown emblem.",
        ),
    ),
    "ramayana-mithila-kingdom": (
        (
            "ayodhya.png",
            "Traditional illustration — Ayodhya Kingdom palace domes along the Sarayu River.",
            "Illustration of sandstone palace domes lit by evening oil lamps beside the Sarayu River.",
        ),
        (
            "chitrakoot.png",
            "Traditional illustration — Chitrakoot Forest woodland hermitage.",
            "Illustration of a peaceful riverside hermitage nestled among forested hills.",
        ),
    ),
    "ramayana-chitrakoot-forest": (
        (
            "ayodhya.png",
            "Traditional illustration — Ayodhya Kingdom before the forest exile.",
            "Illustration showing riverside palace spires in Ayodhya at twilight.",
        ),
        (
            "panchavati.png",
            "Traditional illustration — Panchavati banyan clearing and golden deer.",
            "Illustration of five banyan trees beside a riverbank clearing illuminated in warm sunlight.",
        ),
    ),
    "ramayana-panchavati": (
        (
            "chitrakoot.png",
            "Traditional illustration — Earlier exile hermitage at Chitrakoot Forest.",
            "Illustration of a thatched cottage beside a winding forest river and green hills.",
        ),
        (
            "kishkindha.png",
            "Traditional illustration — Kishkindha cliffs and Pampa Lake.",
            "Illustration of granite boulder cliffs overlooking a lotus-covered lake at dawn.",
        ),
    ),
    "ramayana-kishkindha-kingdom": (
        (
            "panchavati.png",
            "Traditional illustration — Panchavati grove where the search began.",
            "Illustration of tall banyan trees and a sunlit clearing along the Godavari river.",
        ),
        (
            "rameswaram.png",
            "Traditional illustration — Rameswaram shore and stone causeway.",
            "Illustration of a stone causeway stretching across blue sea waves toward the horizon.",
        ),
    ),
    "ramayana-rameswaram-ram-setu": (
        (
            "kishkindha.png",
            "Traditional illustration — Kishkindha Kingdom allies before the sea crossing.",
            "Illustration of rocky hills rising above Pampa Lake under dawn clouds.",
        ),
        (
            "lanka.png",
            "Traditional illustration — Lanka citadel across the ocean.",
            "Illustration of golden-spired island ramparts standing above coastal waves and green gardens.",
        ),
    ),
    "ramayana-lanka-kingdom": (
        (
            "rameswaram.png",
            "Traditional illustration — Ram Setu crossing leading to Lanka.",
            "Illustration of stepping stones bridging blue ocean waves toward the distant coast.",
        ),
        (
            "rama_pattabhishekam.png",
            "Traditional illustration — Triumphant return and Rama Pattabhishekam.",
            "Illustration of an ornate golden throne canopy lit by festive lamps.",
        ),
    ),
    "ramayana-rama-pattabhishekam": (
        (
            "ayodhya.png",
            "Traditional illustration — Illuminated Ayodhya cityscape welcoming Rama's return.",
            "Illustration of glowing oil lamps lining riverside steps and palace domes in Ayodhya.",
        ),
        (
            "lanka.png",
            "Traditional illustration — Victory in Lanka preceding the return to Ayodhya.",
            "Illustration of Lanka's golden island ramparts beside dark sea waves.",
        ),
    ),
    "indian-freedom-struggle-1857-1947": (
        (
            "independence_1947.png",
            "Educational illustration — Independence in 1947 and India's constitutional era.",
            "Illustration featuring a parliamentary dome, central blue wheel, and ascending rocket.",
        ),
        (
            "modern_period.jpg",
            "Educational illustration — 20th-century global change and communications.",
            "Illustration combining an orbital satellite, radio transmission tower, and desktop computer.",
        ),
    ),
    "india-post-independence-1947-2000": (
        (
            "indian_freedom_struggle.png",
            "Educational illustration — Mass movements of the 1857–1947 freedom struggle.",
            "Illustration showing a deep-blue wheel emblem above a warm saffron coastal horizon.",
        ),
        (
            "modern_period.jpg",
            "Educational illustration — Late-20th-century spaceflight and computing milestones.",
            "Illustration displaying an orbital satellite, radio tower, and classic computer system.",
        ),
    ),
}


def _select_relevant_images(
    sources: list[object],
    max_images: int = 3,
) -> list[tuple[Path, str, str]]:
    selected: list[tuple[Path, str, str]] = []
    seen_files: set[str] = set()
    candidates: list[tuple[str, str, str]] = []
    for source in sources:
        if not isinstance(source, dict):
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str):
            continue
        primary = SOURCE_IMAGES.get(source_id)
        if primary is not None:
            candidates.append(primary)
        candidates.extend(SOURCE_GALLERY_EXTRAS.get(source_id, ()))

    for filename, caption, alt_text in candidates:
        if filename in seen_files:
            continue
        image_path = IMAGES_DIR / filename
        if image_path.is_file():
            seen_files.add(filename)
            selected.append((image_path, caption, alt_text))
        if len(selected) == max_images:
            break
    return selected


def _render_relevant_images(sources: list[object]) -> None:
    images = _select_relevant_images(sources)
    if not images:
        return
    st.caption(
        "Related visual context"
        if len(images) == 1
        else f"Related visual context ({len(images)} images)"
    )
    if len(images) == 1:
        image_path, caption, alt_text = images[0]
        st.image(
            str(image_path),
            caption=caption,
            alt=alt_text,
            width="stretch",
        )
        return
    columns = st.columns(len(images))
    for col, (image_path, caption, alt_text) in zip(columns, images):
        with col:
            st.image(
                str(image_path),
                caption=caption,
                alt=alt_text,
                width="stretch",
            )


def _clean_text_for_speech(text: str) -> str:
    cleaned = re.sub(r"\s*\[[a-z0-9-]+\]", "", text)
    cleaned = re.sub(r"^#{1,6}\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"^\s*[-*]\s+", "", cleaned, flags=re.MULTILINE)
    cleaned = cleaned.replace("**", "").replace("__", "").replace("`", "")
    cleaned = re.sub(r"\s+([.,!?;:])", r"\1", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def _build_response_speech_text(response: dict[str, object]) -> str:
    if response.get("status") == "refused":
        refusal_reason = response.get("refusal_reason")
        reason_text = (
            refusal_reason.strip()
            if isinstance(refusal_reason, str) and refusal_reason.strip()
            else "The local reference collection cannot verify this request."
        )
        return _clean_text_for_speech(reason_text)

    parts: list[str] = []
    documented_answer = response.get("documented_answer")
    if isinstance(documented_answer, str) and documented_answer.strip():
        parts.append(_clean_text_for_speech(documented_answer))

    timeline = response.get("timeline")
    if isinstance(timeline, list) and timeline:
        timeline_lines: list[str] = []
        for item in timeline:
            if not isinstance(item, dict):
                continue
            date_label = str(item.get("date", "")).strip()
            event_text = _clean_text_for_speech(str(item.get("event", "")))
            if date_label and event_text:
                timeline_lines.append(f"{date_label}: {event_text}")
            elif event_text:
                timeline_lines.append(event_text)
        if timeline_lines:
            parts.append("Timeline. " + " ".join(timeline_lines))

    fictional_dialogue = response.get("fictional_dialogue")
    if isinstance(fictional_dialogue, str) and fictional_dialogue.strip():
        parts.append(
            "Fictional dialogue, not a historical quotation. "
            + _clean_text_for_speech(fictional_dialogue)
        )

    return " ".join(part for part in parts if part).strip()


def _build_saved_message_speech_text(content: str, response_type: object) -> str:
    cleaned = _clean_text_for_speech(content)
    if not cleaned:
        return ""
    if response_type == "fictional_dialogue":
        return f"Fictional dialogue, not a historical quotation. {cleaned}"
    return cleaned


def _build_voice_assistant_html(
    speech_text: str,
    player_id: str,
    auto_play: bool = False,
) -> str:
    payload = json.dumps(
        {
            "text": speech_text,
            "playerId": player_id,
            "autoPlay": auto_play,
        }
    )
    safe_payload = (
        payload.replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * {{
    box-sizing: border-box;
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  }}
  body {{
    margin: 0;
    padding: 2px 0;
    background: transparent;
    color: #1e293b;
  }}
  .tt-voice-bar {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
    padding: 10px 12px;
    border-radius: 12px;
    border: 1px solid rgba(124, 58, 237, 0.28);
    background: linear-gradient(135deg, rgba(124, 58, 237, 0.08), rgba(14, 165, 233, 0.08));
  }}
  .tt-voice-title {{
    font-size: 12px;
    font-weight: 700;
    color: #5b21b6;
    letter-spacing: 0.02em;
    margin-right: 4px;
  }}
  .tt-btn {{
    border: 1px solid rgba(124, 58, 237, 0.35);
    background: #ffffff;
    color: #1e293b;
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
  }}
  .tt-btn-primary {{
    background: #6d28d9;
    border-color: #6d28d9;
    color: #ffffff;
  }}
  .tt-btn:disabled {{
    opacity: 0.5;
    cursor: not-allowed;
  }}
  .tt-select {{
    border: 1px solid rgba(148, 163, 184, 0.65);
    background: #ffffff;
    color: #1e293b;
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 12px;
    max-width: 170px;
  }}
  .tt-status {{
    margin-left: auto;
    font-size: 12px;
    color: #475569;
    font-weight: 500;
  }}
</style>
</head>
<body>
  <div class="tt-voice-bar" role="region" aria-label="Answer voice assistant">
    <span class="tt-voice-title">Voice assistant</span>
    <button id="playBtn" class="tt-btn tt-btn-primary" type="button">Listen</button>
    <button id="pauseBtn" class="tt-btn" type="button" disabled>Pause</button>
    <button id="stopBtn" class="tt-btn" type="button" disabled>Stop</button>
    <select id="rateSelect" class="tt-select" aria-label="Speech speed">
      <option value="0.85">0.85x</option>
      <option value="1" selected>1.0x</option>
      <option value="1.15">1.15x</option>
      <option value="1.3">1.3x</option>
    </select>
    <select id="voiceSelect" class="tt-select" aria-label="Voice selection">
      <option value="">Default voice</option>
    </select>
    <span id="statusText" class="tt-status" aria-live="polite">Ready</span>
  </div>
  <script id="tts-payload" type="application/json">{safe_payload}</script>
  <script>
    (() => {{
      const payload = JSON.parse(document.getElementById("tts-payload").textContent);
      const playBtn = document.getElementById("playBtn");
      const pauseBtn = document.getElementById("pauseBtn");
      const stopBtn = document.getElementById("stopBtn");
      const rateSelect = document.getElementById("rateSelect");
      const voiceSelect = document.getElementById("voiceSelect");
      const statusText = document.getElementById("statusText");

      let hostWindow = window;
      try {{
        if (window.parent && "speechSynthesis" in window.parent) {{
          hostWindow = window.parent;
        }}
      }} catch (_err) {{
        hostWindow = window;
      }}

      const synth = hostWindow.speechSynthesis;
      if (!synth || typeof SpeechSynthesisUtterance === "undefined") {{
        playBtn.disabled = true;
        statusText.textContent = "Voice playback unavailable in this browser";
        return;
      }}

      let voices = [];
      let stopped = false;

      function populateVoices() {{
        voices = synth.getVoices() || [];
        const previous = voiceSelect.value;
        voiceSelect.innerHTML = '<option value="">Default voice</option>';
        voices.forEach((voice, idx) => {{
          const option = document.createElement("option");
          option.value = String(idx);
          option.textContent = voice.name + (voice.lang ? " (" + voice.lang + ")" : "");
          voiceSelect.appendChild(option);
        }});
        if (previous) {{
          voiceSelect.value = previous;
        }}
      }}

      populateVoices();
      if (typeof synth.onvoiceschanged !== "undefined") {{
        synth.addEventListener("voiceschanged", populateVoices);
      }}

      function splitIntoChunks(text) {{
        const sentences = text.match(/[^.!?]+[.!?]*\\s*/g) || [text];
        const chunks = [];
        let current = "";
        for (const sentence of sentences) {{
          const trimmed = sentence.trim();
          if (!trimmed) continue;
          if ((current + " " + trimmed).trim().length <= 220) {{
            current = (current + " " + trimmed).trim();
          }} else {{
            if (current) chunks.push(current);
            current = trimmed;
          }}
        }}
        if (current) chunks.push(current);
        return chunks.length ? chunks : [text];
      }}

      function setIdleState(label) {{
        playBtn.textContent = "Listen";
        playBtn.disabled = false;
        pauseBtn.disabled = true;
        stopBtn.disabled = true;
        statusText.textContent = label;
      }}

      function speakChunks(chunks, index) {{
        if (stopped || index >= chunks.length) {{
          setIdleState(stopped ? "Stopped" : "Finished");
          return;
        }}
        const utterance = new SpeechSynthesisUtterance(chunks[index]);
        utterance.rate = Number(rateSelect.value) || 1;
        const voiceIdx = voiceSelect.value;
        if (voiceIdx !== "" && voices[Number(voiceIdx)]) {{
          utterance.voice = voices[Number(voiceIdx)];
        }}
        utterance.onend = () => speakChunks(chunks, index + 1);
        utterance.onerror = () => {{
          stopped = true;
          setIdleState("Playback stopped");
        }};
        synth.speak(utterance);
      }}

      function startPlayback() {{
        stopped = true;
        synth.cancel();
        stopped = false;
        const chunks = splitIntoChunks(payload.text);
        playBtn.textContent = "Restart";
        pauseBtn.disabled = false;
        stopBtn.disabled = false;
        statusText.textContent = "Speaking...";
        speakChunks(chunks, 0);
      }}

      playBtn.addEventListener("click", () => {{
        if (synth.paused) {{
          synth.resume();
          pauseBtn.disabled = false;
          stopBtn.disabled = false;
          statusText.textContent = "Speaking...";
          return;
        }}
        startPlayback();
      }});

      pauseBtn.addEventListener("click", () => {{
        if (synth.speaking && !synth.paused) {{
          synth.pause();
          playBtn.textContent = "Resume";
          pauseBtn.disabled = true;
          statusText.textContent = "Paused";
        }}
      }});

      stopBtn.addEventListener("click", () => {{
        stopped = true;
        synth.cancel();
        setIdleState("Stopped");
      }});

      if (payload.autoPlay && payload.text) {{
        startPlayback();
      }}
    }})();
  </script>
</body>
</html>"""


def _render_voice_assistant(
    speech_text: str,
    player_id: str,
    auto_play: bool = False,
) -> None:
    if not speech_text.strip():
        return
    st.iframe(
        _build_voice_assistant_html(
            speech_text=speech_text,
            player_id=player_id,
            auto_play=auto_play,
        ),
        width="stretch",
        height="content",
        alt="Answer voice assistant audio controls",
    )


def _render_assistant_response(
    response: dict[str, object],
    card_id: str,
) -> None:
    if response["status"] == "refused":
        refusal_reason = response["refusal_reason"]
        reason_text = (
            refusal_reason.strip()
            if isinstance(refusal_reason, str) and refusal_reason.strip()
            else "The local reference collection cannot verify this request."
        )
        with st.container(border=True, key=f"refusal_card_{card_id}"):
            st.html("<span class='tt-badge tt-badge-refusal'>Refusal</span>")
            st.markdown(reason_text)

    documented_answer = response["documented_answer"]
    if isinstance(documented_answer, str) and documented_answer.strip():
        with st.container(border=True, key=f"doc_card_{card_id}"):
            st.html(
                "<span class='tt-badge tt-badge-documented'>"
                "Documented answer"
                "</span>"
            )
            st.markdown(documented_answer.strip())

    timeline = response["timeline"]
    if isinstance(timeline, list) and timeline:
        timeline_html = _render_timeline_html(timeline)
        if timeline_html:
            st.html(
                "<span class='tt-badge tt-badge-timeline'>Timeline</span>"
                f"{timeline_html}"
            )

    fictional_dialogue = response["fictional_dialogue"]
    if isinstance(fictional_dialogue, str) and fictional_dialogue.strip():
        with st.container(border=True, key=f"fiction_card_{card_id}"):
            st.html(
                "<span class='tt-badge tt-badge-fiction'>"
                "Fictional dialogue — not a historical quotation"
                "</span>"
            )
            st.markdown(fictional_dialogue.strip())

    sources = response["sources"]
    if isinstance(sources, list) and sources:
        if response["status"] == "answered":
            _render_relevant_images(sources)
        sources_html = _render_sources_html(sources)
        if sources_html:
            st.html(sources_html)

    speech_text = _build_response_speech_text(response)
    should_auto_play = bool(
        st.session_state.get("auto_read_answers")
        and st.session_state.get("last_spoken_message_id") != card_id
    )
    if should_auto_play:
        st.session_state.last_spoken_message_id = card_id
    _render_voice_assistant(
        speech_text,
        player_id=f"live_{card_id}",
        auto_play=should_auto_play,
    )


def _render_saved_message(
    message: dict[str, object],
    sources: list[object],
) -> None:
    role = str(message["role"])
    message_id = str(message["id"])
    content = str(message["content"])

    if role == "user":
        with st.container(border=True, key=f"user_card_{message_id}"):
            st.markdown(content)
        return

    response_type = message.get("response_type")
    card_prefix, badge_class, badge_label = RESPONSE_BADGES.get(
        response_type if isinstance(response_type, str) else "",
        ("doc_card", "tt-badge-documented", "Assistant response"),
    )
    with st.container(border=True, key=f"{card_prefix}_history_{message_id}"):
        st.html(
            f"<span class='tt-badge {badge_class}'>"
            f"{html.escape(badge_label)}"
            "</span>"
        )
        st.markdown(content)
        if sources:
            if response_type != "none":
                _render_relevant_images(sources)
            sources_html = _render_sources_html(sources)
            if sources_html:
                st.html(sources_html)
        speech_text = _build_saved_message_speech_text(content, response_type)
        _render_voice_assistant(
            speech_text,
            player_id=f"saved_{message_id}",
            auto_play=False,
        )


_load_streamlit_secrets()

try:
    initialize_database()
    load_corpus(db_path=DEFAULT_DB_PATH)
except sqlite3.Error:
    st.error("Chat history database is unavailable.")
    st.stop()
except ValueError as error:
    st.error(str(error))
    st.stop()

st.html(APP_CSS)
st.html(
    """
    <header class="tt-hero">
        <span class="tt-eyebrow">Curated archive · Source-grounded history</span>
        <h1>Time Traveler</h1>
        <p>
            Explore reviewed historical notes with cited answers, grounded timelines,
            and clearly labeled educational role-play.
        </p>
    </header>
    """
)

if "auth_user_id" not in st.session_state:
    st.session_state.auth_user_id = None
if "auth_username" not in st.session_state:
    st.session_state.auth_username = None
if "auth_email" not in st.session_state:
    st.session_state.auth_email = None
if "auth_page" not in st.session_state:
    st.session_state.auth_page = "Login"
if "auto_read_answers" not in st.session_state:
    st.session_state.auto_read_answers = False


def _reset_user_session_state() -> None:
    st.session_state.auth_user_id = None
    st.session_state.auth_username = None
    st.session_state.auth_email = None
    st.session_state.auth_page = "Login"
    st.session_state.current_session_id = None
    st.session_state.pop("last_response", None)
    st.session_state.pop("last_assistant_message_id", None)
    st.session_state.pop("last_spoken_message_id", None)


if st.session_state.auth_user_id is None:
    with st.container(border=True, key="auth_gate_card"):
        selected_page = st.segmented_control(
            "Account page",
            options=["Login", "Register"],
            default=st.session_state.auth_page,
            label_visibility="collapsed",
            key="auth_page_nav",
        )
        if selected_page in ("Login", "Register"):
            st.session_state.auth_page = selected_page

        if st.session_state.auth_page == "Login":
            st.subheader("Login", icon=":material/login:")
            st.caption("Sign in with your username or email address to continue.")
            with st.form("login_form"):
                login_identifier = st.text_input(
                    "Username or email",
                    placeholder="e.g. student_01 or student@example.com",
                    key="login_identifier",
                )
                login_password = st.text_input(
                    "Password",
                    type="password",
                    key="login_password",
                )
                login_submitted = st.form_submit_button(
                    "Sign in",
                    key="login_submit_button",
                )
            if login_submitted:
                try:
                    auth_info = authenticate_user(
                        login_identifier,
                        login_password,
                        db_path=DEFAULT_DB_PATH,
                    )
                    st.session_state.auth_user_id = auth_info["user_id"]
                    st.session_state.auth_username = auth_info["username"]
                    st.session_state.auth_email = auth_info["email"]
                    st.rerun()
                except (ValueError, PermissionError) as error:
                    st.error(str(error))
                except sqlite3.Error:
                    st.error("Authentication database is unavailable.")
        else:
            st.subheader("Register", icon=":material/person_add:")
            st.caption("Create an account with a username and email address.")
            with st.form("register_form"):
                reg_username = st.text_input(
                    "Username",
                    placeholder="3–40 letters, numbers, '.', '_', '-'",
                    key="register_username",
                )
                reg_email = st.text_input(
                    "Email",
                    placeholder="student@example.com",
                    key="register_email",
                )
                reg_password = st.text_input(
                    "Password",
                    type="password",
                    help="Minimum 8 characters",
                    key="register_password",
                )
                reg_confirm_password = st.text_input(
                    "Confirm password",
                    type="password",
                    key="register_confirm_password",
                )
                reg_submitted = st.form_submit_button(
                    "Create account",
                    key="register_submit_button",
                )
            if reg_submitted:
                if reg_password != reg_confirm_password:
                    st.error("Passwords do not match.")
                else:
                    try:
                        reg = register_user(
                            reg_username,
                            reg_email,
                            reg_password,
                            db_path=DEFAULT_DB_PATH,
                        )
                        st.session_state.auth_user_id = reg["user_id"]
                        st.session_state.auth_username = reg["username"]
                        st.session_state.auth_email = reg["email"]
                        st.rerun()
                    except ValueError as error:
                        st.error(str(error))
                    except sqlite3.Error:
                        st.error("Could not create user account.")

    st.stop()

with st.container(horizontal=True, vertical_alignment="center"):
    email_label = (
        f" ({st.session_state.auth_email})"
        if st.session_state.auth_email
        else ""
    )
    st.caption(
        f"Signed in as **{st.session_state.auth_username}**{email_label}"
    )
    if st.button("Log out", key="logout_button"):
        _reset_user_session_state()
        st.rerun()

st.subheader("Explore / Chat", icon=":material/explore:")

with st.container(border=True, key="period_card"):
    st.subheader("Choose a period", icon=":material/public:")

    if not SUPPORTED_PERIODS:
        st.info(
            "No verified periods are available yet. "
            "Add reviewed notes to enable selection."
        )
    else:
        st.html(_render_period_cards_html())

    selected_period = st.selectbox(
        "Curated period",
        options=SUPPORTED_PERIODS,
        index=None,
        placeholder=(
            "Choose a period"
            if SUPPORTED_PERIODS
            else "No verified periods available"
        ),
        disabled=not SUPPORTED_PERIODS,
        key="period_select",
    )

    if "current_session_id" not in st.session_state:
        st.session_state.current_session_id = None

    if st.button(
        "Start a new session",
        disabled=selected_period is None,
        key="start_session_button",
    ):
        try:
            st.session_state.current_session_id = start_session(
                selected_period,
                SUPPORTED_PERIODS,
                db_path=DEFAULT_DB_PATH,
                user_id=st.session_state.auth_user_id,
            )
        except ValueError as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not create a new chat session.")

with st.container(horizontal=True, vertical_alignment="center"):
    st.subheader("Conversation", icon=":material/forum:")
    st.toggle(
        "Auto-read answers",
        key="auto_read_answers",
        help="Automatically speak new assistant answers when they arrive.",
    )
st.caption("History is stored locally and may not survive hosted redeployments.")

session_id = st.session_state.current_session_id
if session_id is None:
    st.html(
        _render_empty_state_html(
            "No active session yet",
            "Choose a curated period above to start a session, or submit a question directly after selecting one.",
            selected_period,
        )
    )
else:
    try:
        session = get_session(session_id, db_path=DEFAULT_DB_PATH)
        messages = (
            get_messages(session_id, db_path=DEFAULT_DB_PATH)
            if session is not None
            else []
        )
    except sqlite3.Error:
        st.error("Could not load chat history.")
    else:
        if session is None or session.get("user_id") != st.session_state.auth_user_id:
            st.session_state.current_session_id = None
            st.warning("The current session is no longer available.")
        else:
            st.html(
                "<div class='tt-session-bar'>"
                "<span class='tt-session-pill'>"
                "<span class='tt-session-dot'></span>"
                f"Active period: {html.escape(session['period'])}"
                "</span>"
                "<span class='tt-session-note'>"
                f"Messages: {len(messages)}"
                "</span>"
                "</div>"
            )
            if not messages:
                st.html(
                    _render_empty_state_html(
                        f"Ready to explore {session['period']}",
                        "Try one of these source-grounded questions below:",
                        session["period"],
                    )
                )
            for message in messages:
                last_response = st.session_state.get("last_response")
                if (
                    message["role"] == "assistant"
                    and message["id"]
                    == st.session_state.get("last_assistant_message_id")
                    and isinstance(last_response, dict)
                ):
                    with st.chat_message(message["role"]):
                        _render_assistant_response(
                            last_response,
                            card_id=str(message["id"]),
                        )
                    continue
                try:
                    sources = json.loads(message["sources_json"])
                except (json.JSONDecodeError, TypeError, UnicodeDecodeError):
                    with st.chat_message(message["role"]):
                        st.error(
                            "Saved source references could not be read; "
                            "this message was hidden."
                        )
                    continue
                if not isinstance(sources, list) or not all(
                    isinstance(source, dict)
                    and set(source) == {"id", "title", "citation"}
                    and all(
                        isinstance(source[field], str) and source[field].strip()
                        for field in ("id", "title", "citation")
                    )
                    for source in sources
                ):
                    with st.chat_message(message["role"]):
                        st.error(
                            "Saved source references are invalid; "
                            "this message was hidden."
                        )
                    continue

                with st.chat_message(message["role"]):
                    _render_saved_message(message, sources)

with st.form("question_form"):
    question = st.text_area(
        "Ask a question",
        placeholder="Ask about documented events, request a timeline, or explore historical context...",
        key="question_input",
    )
    submitted = st.form_submit_button("Send", key="send_question_button")

if submitted:
    if not question.strip():
        st.error("Enter a question before submitting.")
    elif selected_period is None:
        if not SUPPORTED_PERIODS:
            st.warning(
                "Questions are unavailable until a verified period is added."
            )
        else:
            st.warning("Choose a curated period before submitting a question.")
    else:
        try:
            with st.spinner("Searching reviewed notes and consulting Gemini..."):
                result = answer_question(
                    question,
                    selected_period,
                    SUPPORTED_PERIODS,
                    db_path=DEFAULT_DB_PATH,
                    session_id=st.session_state.current_session_id,
                    user_id=st.session_state.auth_user_id,
                )
            st.session_state.current_session_id = result["session_id"]
            st.session_state.last_response = result
            st.session_state.last_assistant_message_id = result[
                "assistant_message_id"
            ]
            st.rerun()
        except ValueError as error:
            st.error(str(error))
        except RuntimeError as error:
            st.error(str(error))
        except sqlite3.Error:
            st.error("Could not save the conversation.")

st.html(
    """
    <footer class="tt-footer">
        Answers are grounded only in the reviewed local notes and should not replace
        a textbook, teacher, or scholarly verification.
    </footer>
    """
)
