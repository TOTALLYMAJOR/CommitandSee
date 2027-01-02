"""Regression checks against disposable Git history."""
import unittest

import local_insights
import test_local_insights as fixtures


class IntelligenceTests(unittest.TestCase):
    setUp = fixtures.LocalInsightTests.setUp
    git = fixtures.LocalInsightTests.git
    write = fixtures.LocalInsightTests.write
    commit = fixtures.LocalInsightTests.commit
    hashes = fixtures.LocalInsightTests.hashes

    def graph(self):
        before = self.hashes()
        result = local_insights.history_graph(self.repo, self.repo/'.git')
        self.assertEqual(self.hashes(), before)
        return result

    def test_local_tip_dates_exclude_tags_and_cached_remotes(self):
        self.git('branch', 'old-topic')
        self.git('tag', 'v1')
        self.git('update-ref', 'refs/remotes/origin/topic', self.base)
        self.write('new', 'work')
        self.commit('newer')
        graph = self.graph()
        tips = {tip['name']: tip for tip in graph['branches']}
        self.assertEqual(set(tips), {'main', 'old-topic'})
        self.assertEqual(tips['old-topic']['oid'], self.base)
        self.assertEqual(tips['old-topic']['time'], int(self.git('show', '-s', '--format=%ct', self.base)))
        self.assertFalse(graph['branches_limited'])

    def test_tasks_are_committed_metadata_only(self):
        import json
        task = dict(id='CAS-1', status='paused', title='Private',
                    evidence='sensitive text', depends_on=['CAS-2'])
        self.write('backlog.json', json.dumps({'tasks': [task]}))
        self.commit('record paused work')
        self.write('backlog.json', 'uncommitted')
        graph = self.graph()
        self.assertEqual(graph['tasks'], [dict(id='CAS-1', status='paused',
                         dependencies=['CAS-2'], source='backlog.json', evidence=True)])
        self.assertNotIn('Private', json.dumps(graph))
        self.assertNotIn('sensitive text', json.dumps(graph))
        self.commit('malformed')
        self.assertIsNone(self.graph()['tasks'])
