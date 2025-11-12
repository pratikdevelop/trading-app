import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  ActivityIndicator,
  Dimensions,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useAuth } from '../../contexts/AuthContext';
import axios from 'axios';
import { PieChart } from 'react-native-gifted-charts';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;
const { width } = Dimensions.get('window');

export default function PortfolioScreen() {
  const { token, refreshUser } = useAuth();
  const router = useRouter();
  const [portfolio, setPortfolio] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    loadPortfolio();
  }, []);

  const loadPortfolio = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/portfolio`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setPortfolio(response.data);
      await refreshUser();
    } catch (error) {
      console.error('Error loading portfolio:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadPortfolio();
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#10B981" />
      </View>
    );
  }

  const totalValue = portfolio?.total_value || 0;
  const totalInvested = portfolio?.total_invested || 0;
  const cashBalance = portfolio?.cash_balance || 0;
  const totalProfitLoss = portfolio?.total_profit_loss || 0;
  const totalProfitLossPercent = portfolio?.total_profit_loss_percent || 0;
  const holdings = portfolio?.holdings || [];

  // Prepare pie chart data
  const pieChartData = holdings.map((holding: any, index: number) => {
    const colors = ['#10B981', '#3B82F6', '#8B5CF6', '#F59E0B', '#EF4444', '#EC4899', '#06B6D4'];
    return {
      value: holding.current_value,
      color: colors[index % colors.length],
      text: holding.symbol,
    };
  });

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScrollView
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#10B981" />
        }
      >
        <View style={styles.header}>
          <Text style={styles.headerTitle}>Portfolio</Text>
        </View>

        <View style={styles.summaryCard}>
          <Text style={styles.summaryLabel}>Total Value</Text>
          <Text style={styles.summaryValue}>
            ${(totalValue + cashBalance).toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </Text>

          {totalInvested > 0 && (
            <View style={styles.profitLossContainer}>
              <View style={[styles.profitLossBadge, totalProfitLoss >= 0 ? styles.profitBadge : styles.lossBadge]}>
                <Ionicons
                  name={totalProfitLoss >= 0 ? 'trending-up' : 'trending-down'}
                  size={16}
                  color={totalProfitLoss >= 0 ? '#10B981' : '#EF4444'}
                />
                <Text style={[styles.profitLossText, totalProfitLoss >= 0 ? styles.profitText : styles.lossText]}>
                  ${Math.abs(totalProfitLoss).toLocaleString('en-US', { minimumFractionDigits: 2 })} ({totalProfitLossPercent >= 0 ? '+' : ''}{totalProfitLossPercent.toFixed(2)}%)
                </Text>
              </View>
            </View>
          )}

          <View style={styles.statsRow}>
            <View style={styles.statItem}>
              <Text style={styles.statLabel}>Invested</Text>
              <Text style={styles.statValue}>${totalInvested.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
            </View>
            <View style={styles.statDivider} />
            <View style={styles.statItem}>
              <Text style={styles.statLabel}>Cash</Text>
              <Text style={styles.statValue}>${cashBalance.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
            </View>
          </View>
        </View>

        {holdings.length > 0 ? (
          <>
            <View style={styles.chartSection}>
              <Text style={styles.sectionTitle}>Asset Allocation</Text>
              <View style={styles.chartContainer}>
                <PieChart
                  data={pieChartData}
                  radius={width * 0.3}
                  textColor="#FFFFFF"
                  textSize={12}
                  showText={false}
                  focusOnPress
                  donut
                  innerRadius={width * 0.18}
                  innerCircleColor="#1E293B"
                  centerLabelComponent={() => (
                    <View style={styles.chartCenter}>
                      <Text style={styles.chartCenterValue}>${totalValue.toLocaleString('en-US', { maximumFractionDigits: 0 })}</Text>
                      <Text style={styles.chartCenterLabel}>Holdings</Text>
                    </View>
                  )}
                />
              </View>

              <View style={styles.legendContainer}>
                {holdings.map((holding: any, index: number) => {
                  const colors = ['#10B981', '#3B82F6', '#8B5CF6', '#F59E0B', '#EF4444', '#EC4899', '#06B6D4'];
                  const percentage = ((holding.current_value / totalValue) * 100).toFixed(1);
                  return (
                    <View key={index} style={styles.legendItem}>
                      <View style={[styles.legendColor, { backgroundColor: colors[index % colors.length] }]} />
                      <Text style={styles.legendSymbol}>{holding.symbol}</Text>
                      <Text style={styles.legendPercentage}>{percentage}%</Text>
                    </View>
                  );
                })}
              </View>
            </View>

            <View style={styles.holdingsSection}>
              <Text style={styles.sectionTitle}>Your Holdings</Text>
              {holdings.map((holding: any, index: number) => (
                <TouchableOpacity
                  key={index}
                  style={styles.holdingCard}
                  onPress={() => router.push(`/stock/${holding.symbol}`)}
                >
                  <View style={styles.holdingHeader}>
                    <View style={styles.holdingLeft}>
                      <Text style={styles.holdingSymbol}>{holding.symbol}</Text>
                      <Text style={styles.holdingName}>{holding.name}</Text>
                    </View>
                    <View style={styles.holdingRight}>
                      <Text style={styles.holdingValue}>
                        ${holding.current_value.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                      </Text>
                      <View style={[styles.holdingChangeBadge, holding.profit_loss >= 0 ? styles.profitBadge : styles.lossBadge]}>
                        <Text style={[styles.holdingChangeText, holding.profit_loss >= 0 ? styles.profitText : styles.lossText]}>
                          {holding.profit_loss >= 0 ? '+' : ''}${Math.abs(holding.profit_loss).toFixed(2)} ({holding.profit_loss_percent >= 0 ? '+' : ''}{holding.profit_loss_percent.toFixed(2)}%)
                        </Text>
                      </View>
                    </View>
                  </View>

                  <View style={styles.holdingDetails}>
                    <Text style={styles.holdingDetailText}>
                      {holding.quantity} shares @ ${holding.average_price.toFixed(2)}
                    </Text>
                    <Text style={styles.holdingDetailText}>
                      Current: ${holding.current_price.toFixed(2)}
                    </Text>
                  </View>
                </TouchableOpacity>
              ))}
            </View>
          </>
        ) : (
          <View style={styles.emptyState}>
            <Ionicons name="pie-chart-outline" size={64} color="#64748B" />
            <Text style={styles.emptyTitle}>No Holdings Yet</Text>
            <Text style={styles.emptyText}>Start building your portfolio by buying stocks</Text>
            <TouchableOpacity
              style={styles.emptyButton}
              onPress={() => router.push('/market')}
            >
              <Text style={styles.emptyButtonText}>Explore Market</Text>
            </TouchableOpacity>
          </View>
        )}
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0F172A',
  },
  loadingContainer: {
    flex: 1,
    backgroundColor: '#0F172A',
    alignItems: 'center',
    justifyContent: 'center',
  },
  header: {
    padding: 20,
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  summaryCard: {
    backgroundColor: '#1E293B',
    marginHorizontal: 20,
    marginBottom: 24,
    padding: 24,
    borderRadius: 16,
  },
  summaryLabel: {
    fontSize: 14,
    color: '#94A3B8',
  },
  summaryValue: {
    fontSize: 36,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 8,
  },
  profitLossContainer: {
    marginTop: 12,
  },
  profitLossBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    alignSelf: 'flex-start',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
    gap: 6,
  },
  profitBadge: {
    backgroundColor: 'rgba(16, 185, 129, 0.1)',
  },
  lossBadge: {
    backgroundColor: 'rgba(239, 68, 68, 0.1)',
  },
  profitLossText: {
    fontSize: 14,
    fontWeight: '600',
  },
  profitText: {
    color: '#10B981',
  },
  lossText: {
    color: '#EF4444',
  },
  statsRow: {
    flexDirection: 'row',
    marginTop: 24,
    paddingTop: 24,
    borderTopWidth: 1,
    borderTopColor: '#334155',
  },
  statItem: {
    flex: 1,
  },
  statDivider: {
    width: 1,
    backgroundColor: '#334155',
    marginHorizontal: 16,
  },
  statLabel: {
    fontSize: 12,
    color: '#94A3B8',
  },
  statValue: {
    fontSize: 18,
    fontWeight: '600',
    color: '#FFFFFF',
    marginTop: 4,
  },
  chartSection: {
    paddingHorizontal: 20,
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 16,
  },
  chartContainer: {
    alignItems: 'center',
    backgroundColor: '#1E293B',
    padding: 20,
    borderRadius: 16,
    marginBottom: 16,
  },
  chartCenter: {
    alignItems: 'center',
  },
  chartCenterValue: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  chartCenterLabel: {
    fontSize: 12,
    color: '#94A3B8',
    marginTop: 4,
  },
  legendContainer: {
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 16,
  },
  legendItem: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 12,
  },
  legendColor: {
    width: 16,
    height: 16,
    borderRadius: 4,
    marginRight: 12,
  },
  legendSymbol: {
    flex: 1,
    fontSize: 14,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  legendPercentage: {
    fontSize: 14,
    fontWeight: '600',
    color: '#94A3B8',
  },
  holdingsSection: {
    paddingHorizontal: 20,
    paddingBottom: 24,
  },
  holdingCard: {
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  holdingHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  holdingLeft: {
    flex: 1,
  },
  holdingSymbol: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  holdingName: {
    fontSize: 12,
    color: '#94A3B8',
    marginTop: 4,
  },
  holdingRight: {
    alignItems: 'flex-end',
  },
  holdingValue: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  holdingChangeBadge: {
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
  },
  holdingChangeText: {
    fontSize: 12,
    fontWeight: '600',
  },
  holdingDetails: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    paddingTop: 12,
    borderTopWidth: 1,
    borderTopColor: '#334155',
  },
  holdingDetailText: {
    fontSize: 12,
    color: '#94A3B8',
  },
  emptyState: {
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 60,
    paddingHorizontal: 40,
  },
  emptyTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 16,
    marginBottom: 8,
  },
  emptyText: {
    fontSize: 14,
    color: '#94A3B8',
    textAlign: 'center',
    marginBottom: 24,
  },
  emptyButton: {
    backgroundColor: '#10B981',
    paddingHorizontal: 24,
    paddingVertical: 12,
    borderRadius: 12,
  },
  emptyButtonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFFFFF',
  },
});
