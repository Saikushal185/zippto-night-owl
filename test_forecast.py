"""Small, data-free tests for weekly horizon alignment and uncertainty."""
from math import sqrt, ceil
import unittest

from analysis.forecast import MODELS, backtest, predict, interval, score


class ForecastChecks(unittest.TestCase):
    def test_rolling_origins_do_not_see_future(self):
        y = [15,18,16,14,12,16,15,21]
        cases = backtest(y)
        self.assertEqual([sum(k==h for _,k,_,_ in cases) for h in range(1,5)], [4,3,2,1])
        for stop,h,actual,forecasts in cases:
            changed = y[:stop]+[10000]*(8-stop)
            other = next(v for s,k,_,v in backtest(changed) if (s,k)==(stop,h))
            self.assertEqual(forecasts,other)
            self.assertEqual(actual,y[stop+h-1])
            self.assertEqual(forecasts[0],y[stop-1])

    def test_constant_and_linear_series(self):
        history = [100]*8
        self.assertEqual(interval(history,4,True),(400,400,400))
        for i in range(len(MODELS)):
            self.assertEqual(score(backtest(history),i),(0,0,0,0))
        self.assertEqual(predict([1,3,5,7],"Linear trend",4),15)
        self.assertEqual(predict([7,5,3,1],"Linear trend",1),0)
        self.assertEqual(predict([8,7,5,3,1],"Four-week mean",4),4)

    def test_cumulative_interval_accounts_for_shared_shocks(self):
        history=[100,101,100,101,100,101,100,101]
        self.assertEqual(interval(history,4),(101,96,106))
        width = ceil(2.364624*sqrt(30))
        self.assertEqual(interval(history,4,True),(404,404-width,404+width))
        self.assertEqual(interval([200,0],1)[1],0)
        with self.assertRaises(ValueError):
            interval([12],4)
