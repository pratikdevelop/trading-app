import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  RefreshControl,
  ActivityIndicator,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter } from 'expo-router';
import { useAuth } from '../../contexts/AuthContext';
import axios from 'axios';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function HomeScreen() {
  const { user, token } = useAuth();
  const router = useRouter();
  const [dashboard, setDashboard] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/dashboard`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setDashboard(response.data);
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadDashboard();
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#10B981" />
      </View>
    );
  }

  const totalAssets = dashboard?.total_assets || 0;
  const portfolioValue = dashboard?.portfolio_value || 0;
  const cashBalance = dashboard?.cash_balance || 0;

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScrollView
        refreshControl={
          <RefreshControl refreshing={refreshing} onRefresh={onRefresh} tintColor="#10B981" />
        }
      >
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Welcome back,</Text>
            <Text style={styles.userName}>{user?.name}</Text>
          </View>
          <TouchableOpacity style={styles.notificationButton}>
            <Ionicons name="notifications-outline" size={24} color="#FFFFFF" />
          </TouchableOpacity>
        </View>

        <View style={styles.portfolioCard}>
          <Text style={styles.portfolioLabel}>Total Assets</Text>
          <Text style={styles.portfolioValue}>${totalAssets.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</Text>
          
          <View style={styles.balanceRow}>
            <View style={styles.balanceItem}>
              <Text style={styles.balanceLabel}>Portfolio</Text>
              <Text style={styles.balanceValue}>${portfolioValue.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
            </View>
            <View style={styles.balanceDivider} />
            <View style={styles.balanceItem}>
              <Text style={styles.balanceLabel}>Cash</Text>
              <Text style={styles.balanceValue}>${cashBalance.toLocaleString('en-US', { minimumFractionDigits: 2 })}</Text>
            </View>
          </View>
        </View>

        {dashboard?.watchlist && dashboard.watchlist.length > 0 && (
          <View style={styles.section}>
            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Watchlist</Text>
              <TouchableOpacity onPress={() => router.push('/market')}>
                <Text style={styles.seeAllText}>See All</Text>
              </TouchableOpacity>
            </View>
            {dashboard.watchlist.map((stock: any, index: number) => (
              <TouchableOpacity
                key={index}
                style={styles.stockCard}
                onPress={() => router.push(`/stock/${stock.symbol}`)}
              >
                <View style={styles.stockInfo}>
                  <Text style={styles.stockSymbol}>{stock.symbol}</Text>
                  <Text style={styles.stockName}>{stock.name}</Text>
                </View>
                <View style={styles.stockRight}>
                  <Text style={styles.stockPrice}>${stock.current_price.toFixed(2)}</Text>
                  <View style={[styles.changeBadge, stock.change_percent >= 0 ? styles.changeBadgePositive : styles.changeBadgeNegative]}>
                    <Ionicons
                      name={stock.change_percent >= 0 ? 'trending-up' : 'trending-down'}
                      size={12}
                      color={stock.change_percent >= 0 ? '#10B981' : '#EF4444'}
                    />
                    <Text style={[styles.changeText, stock.change_percent >= 0 ? styles.changeTextPositive : styles.changeTextNegative]}>
                      {Math.abs(stock.change_percent).toFixed(2)}%
                    </Text>
                  </View>
                </View>
              </TouchableOpacity>
            ))}
          </View>
        )}

        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Market Movers</Text>
          
          <View style={styles.moversContainer}>
            <View style={styles.moverSection}>
              <Text style={styles.moverTitle}>Top Gainers</Text>
              {dashboard?.top_gainers?.map((stock: any, index: number) => (
                <TouchableOpacity
                  key={index}
                  style={styles.moverItem}
                  onPress={() => router.push(`/stock/${stock.symbol}`)}
                >
                  <Text style={styles.moverSymbol}>{stock.symbol}</Text>
                  <Text style={styles.changeTextPositive}>+{stock.change_percent.toFixed(2)}%</Text>
                </TouchableOpacity>
              ))}
            </View>

            <View style={styles.moverSection}>
              <Text style={styles.moverTitle}>Top Losers</Text>
              {dashboard?.top_losers?.map((stock: any, index: number) => (
                <TouchableOpacity
                  key={index}
                  style={styles.moverItem}
                  onPress={() => router.push(`/stock/${stock.symbol}`)}
                >
                  <Text style={styles.moverSymbol}>{stock.symbol}</Text>
                  <Text style={styles.changeTextNegative}>{stock.change_percent.toFixed(2)}%</Text>
                </TouchableOpacity>
              ))}
            </View>
          </View>
        </View>

        {dashboard?.recent_transactions && dashboard.recent_transactions.length > 0 && (
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>Recent Transactions</Text>
            {dashboard.recent_transactions.map((transaction: any, index: number) => (
              <View key={index} style={styles.transactionCard}>
                <View style={[styles.transactionBadge, transaction.type === 'buy' ? styles.buyBadge : styles.sellBadge]}>
                  <Text style={styles.transactionBadgeText}>{transaction.type.toUpperCase()}</Text>
                </View>
                <View style={styles.transactionInfo}>
                  <Text style={styles.transactionSymbol}>{transaction.symbol}</Text>
                  <Text style={styles.transactionDetails}>
                    {transaction.quantity} shares @ ${transaction.price.toFixed(2)}
                  </Text>
                </View>
              </View>
            ))}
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
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
  },
  greeting: {
    fontSize: 14,
    color: '#94A3B8',
  },
  userName: {
    fontSize: 24,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 4,
  },
  notificationButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#1E293B',
    alignItems: 'center',
    justifyContent: 'center',
  },
  portfolioCard: {
    backgroundColor: '#10B981',
    margin: 20,
    padding: 24,
    borderRadius: 16,
  },
  portfolioLabel: {
    fontSize: 14,
    color: '#FFFFFF',
    opacity: 0.9,
  },
  portfolioValue: {
    fontSize: 36,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 8,
  },
  balanceRow: {
    flexDirection: 'row',
    marginTop: 24,
    paddingTop: 24,
    borderTopWidth: 1,
    borderTopColor: 'rgba(255, 255, 255, 0.2)',
  },
  balanceItem: {
    flex: 1,
  },
  balanceDivider: {
    width: 1,
    backgroundColor: 'rgba(255, 255, 255, 0.2)',
    marginHorizontal: 16,
  },
  balanceLabel: {
    fontSize: 12,
    color: '#FFFFFF',
    opacity: 0.8,
  },
  balanceValue: {
    fontSize: 18,
    fontWeight: '600',
    color: '#FFFFFF',
    marginTop: 4,
  },
  section: {
    paddingHorizontal: 20,
    marginBottom: 24,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 16,
  },
  seeAllText: {
    fontSize: 14,
    color: '#10B981',
    fontWeight: '600',
  },
  stockCard: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  stockInfo: {
    flex: 1,
  },
  stockSymbol: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  stockName: {
    fontSize: 12,
    color: '#94A3B8',
    marginTop: 4,
  },
  stockRight: {
    alignItems: 'flex-end',
  },
  stockPrice: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFFFFF',
    marginBottom: 4,
  },
  changeBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 8,
    paddingVertical: 4,
    borderRadius: 6,
    gap: 4,
  },
  changeBadgePositive: {
    backgroundColor: 'rgba(16, 185, 129, 0.1)',
  },
  changeBadgeNegative: {
    backgroundColor: 'rgba(239, 68, 68, 0.1)',
  },
  changeText: {
    fontSize: 12,
    fontWeight: '600',
  },
  changeTextPositive: {
    color: '#10B981',
  },
  changeTextNegative: {
    color: '#EF4444',
  },
  moversContainer: {
    flexDirection: 'row',
    gap: 12,
  },
  moverSection: {
    flex: 1,
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 12,
  },
  moverTitle: {
    fontSize: 14,
    fontWeight: '600',
    color: '#94A3B8',
    marginBottom: 12,
  },
  moverItem: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 8,
  },
  moverSymbol: {
    fontSize: 14,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  transactionCard: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  transactionBadge: {
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
    marginRight: 12,
  },
  buyBadge: {
    backgroundColor: 'rgba(16, 185, 129, 0.2)',
  },
  sellBadge: {
    backgroundColor: 'rgba(239, 68, 68, 0.2)',
  },
  transactionBadgeText: {
    fontSize: 12,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  transactionInfo: {
    flex: 1,
  },
  transactionSymbol: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  transactionDetails: {
    fontSize: 12,
    color: '#94A3B8',
    marginTop: 4,
  },
});
