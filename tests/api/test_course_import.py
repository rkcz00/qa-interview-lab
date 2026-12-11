"""Explicit reviewed source import on disposable PostgreSQL; dev is never used."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import os
import subprocess
import sys

import pytest
from django.core.exceptions import ValidationError
from django.db import connection, connections
from django.utils import timezone

from apps.accounts.models import User
from apps.assessments.models import Attempt, TopicProgress, TopicSectionProgress
from apps.learning.models import Topic, TopicSection
from apps.learning.changes import edit_topics
from apps.learning.tests.test_content import create_bilingual_topic
from apps.practice.models import PracticeTask, PracticeSubmission
from tools import import_sectioned_course as importer
from tools.prepare_python1_pack import build_pack
from .test_attempts import data
from .test_catalog import sign_in
from .test_session import TEST_PASSWORD


def load():
    return importer.import_course(connection.settings_dict['NAME'], confirmed=True)


def test_reviewed_pack_is_reproducible_and_imported_without_legacy_changes(api_client):
    assert build_pack() == importer.approved_pack()
    old = create_bilingual_topic()
    user = User.objects.create_user('course-owner@example.invalid', TEST_PASSWORD)
    mark = TopicProgress.objects.create(user=user,topic=old)
    at=mark.article_read_at
    result=load()
    topic=Topic.objects.get(pk=result.topic_id)
    assert topic.status=='published' and topic.assessment_mode=='sectioned' and topic.curriculum_code=='PYTHON1'
    assert topic.pk!=old.pk and topic.sections.count()==3 and topic.questions.count()==45
    assert list(topic.sections.order_by('position').values_list('questions__section_id',flat=True).distinct()) == list(result.section_ids)
    assert all(section.questions.count()==15 and section.practice_tasks.count()==5 for section in topic.sections.all())
    assert PracticeTask.objects.filter(topic_practice__topic=topic).count()==15
    before=(topic.revision,topic.updated_at,list(topic.questions.values_list('pk',flat=True)),list(topic.practice.tasks.values_list('pk','created_at','updated_at')))
    repeated=load()
    topic.refresh_from_db()
    assert not repeated.created and repeated.topic_id==result.topic_id and repeated.section_ids==result.section_ids
    assert (topic.revision,topic.updated_at,list(topic.questions.values_list('pk',flat=True)),list(topic.practice.tasks.values_list('pk','created_at','updated_at')))==before
    mark.refresh_from_db();assert mark.article_read_at==at
    assert Topic.objects.get(pk=old.pk).assessment_mode=='legacy_topic'
    sign_in(api_client,user)
    for language in ('ru','en'):
        reading=data(api_client.get(f'/api/v1/topics/{topic.pk}/reading/?language={language}'))
        assert reading['assessment_mode']=='sectioned' and len(reading['sections'])==3
        for section in reading['sections']:
            article=data(api_client.get(f"/api/v1/topics/{topic.pk}/sections/{section['section_id']}/?language={language}"))
            assert '{#'+language+'-' in article['section']['article_body']
            assert '<a id=' not in article['section']['article_body']
            assert '## English' not in article['section']['article_body'] and '## Источники' not in article['section']['article_body']
            tasks=data(api_client.get(f"/api/v1/topics/{topic.pk}/sections/{section['section_id']}/practice/?language={language}"))
            assert len(tasks['tasks'])==5
            assert 'expected_answer' not in str(tasks) and 'task_snapshot' not in str(tasks)
    assert not Attempt.objects.exists() and not PracticeSubmission.objects.exists() and not TopicSectionProgress.objects.exists()
    # The actual CLI has a fixed source and safely repeats the already complete import.
    env=dict(os.environ,POSTGRES_DB=connection.settings_dict['NAME'],PYTHONDONTWRITEBYTECODE='1')
    run=subprocess.run([sys.executable,'-B',str(importer.ROOT/'tools/import_sectioned_course.py'),'--database',connection.settings_dict['NAME'],'--confirm-import'],env=env,capture_output=True,timeout=30)
    assert run.returncode==0 and b'state=unchanged' in run.stdout and not run.stderr


@pytest.mark.django_db(transaction=True)
def test_import_conflict_and_final_publication_failure_never_overwrite_or_leave_partial_rows(monkeypatch):
    old=create_bilingual_topic()
    before=Topic.objects.count(),TopicSection.objects.count(),PracticeTask.objects.count()
    original=Topic.validate_for_publication
    def reject(topic):
        original(topic)
        if topic.curriculum_code=='PYTHON1':raise ValidationError('Synthetic publication refusal')
    with monkeypatch.context() as patch:
        patch.setattr(Topic,'validate_for_publication',reject)
        with pytest.raises(ValidationError):load()
    assert (Topic.objects.count(),TopicSection.objects.count(),PracticeTask.objects.count())==before
    result=load();topic=Topic.objects.get(pk=result.topic_id)
    section=topic.sections.first()
    with edit_topics({topic.pk:topic.revision},using='default'):
        translation=section.translations.get(language='ru')
        translation.article_body+='\n\nLocal editor change.'
        from django.db.models import Model
        Model.save(translation)
    revision=Topic.objects.get(pk=topic.pk).revision
    with pytest.raises(importer.CourseImportError,match='content_conflict'):load()
    assert Topic.objects.get(pk=topic.pk).revision==revision
    assert section.translations.get(language='ru').article_body.endswith('Local editor change.')
    assert Topic.objects.filter(pk=old.pk).exists()


@pytest.mark.django_db(transaction=True)
def test_two_concurrent_imports_create_one_complete_course():
    database=connection.settings_dict['NAME']
    def worker():
        connections.close_all()
        try:return importer.import_course(database,confirmed=True)
        finally:connections.close_all()
    with ThreadPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(lambda _:worker(),range(2)))
    assert sorted(result.created for result in results)==[False,True]
    assert len({result.topic_id for result in results})==1
    assert Topic.objects.count()==1 and TopicSection.objects.count()==3 and PracticeTask.objects.count()==15


@pytest.mark.parametrize('defect',['missing_translation','wrong_order','noncanonical_answer','count','extra_field'])
def test_importer_rejects_malformed_pack_before_writes(defect):
    pack=deepcopy(importer.approved_pack())
    if defect=='missing_translation':del pack['sections'][0]['translations']['en']
    elif defect=='wrong_order':pack['sections'][1]['position']=pack['sections'][0]['position']
    elif defect=='noncanonical_answer':pack['sections'][0]['tasks'][0]['normalization_mode']='unknown'
    elif defect=='count':pack['sections'][0]['questions'].pop()
    else:pack['unexpected']='value'
    with pytest.raises((importer.CourseImportError,ValueError)):importer.validate_pack(pack)
