import React, { useState, useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  Modal,
  TextInput,
  KeyboardAvoidingView,
  Platform,
  Alert,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useRouter, useLocalSearchParams } from 'expo-router';
import { useAuth } from '../../contexts/AuthContext';
import axios from 'axios';
import { LineChart } from 'react-native-gifted-charts';

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

export default function StockDetailScreen() {
  const { symbol } = useLocalSearchParams();
  const { token, user, refreshUser } = useAuth();
  const router = useRouter();
  const [stock, setStock] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showBuyModal, setShowBuyModal] = useState(false);
  const [showSellModal, setShowSellModal] = useState(false);
  const [quantity, setQuantity] = useState('');
  const [processing, setProcessing] = useState(false);
  const [inWatchlist, setInWatchlist] = useState(false);
  const [userHolding, setUserHolding] = useState<any>(null);

  useEffect(() => {
    loadStockDetail();
    checkWatchlist();
    loadUserHolding();
  }, []);

  const loadStockDetail = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/stocks/${symbol}`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      setStock(response.data);
    } catch (error) {
      console.error('Error loading stock:', error);
      Alert.alert('Error', 'Failed to load stock details');
    } finally {
      setLoading(false);
    }
  };

  const checkWatchlist = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/watchlist`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const isInWatchlist = response.data.some((item: any) => item.symbol === symbol);
      setInWatchlist(isInWatchlist);
    } catch (error) {
      console.error('Error checking watchlist:', error);
    }
  };

  const loadUserHolding = async () => {
    try {
      const response = await axios.get(`${BACKEND_URL}/api/portfolio`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      const holding = response.data.holdings.find((h: any) => h.symbol === symbol);
      setUserHolding(holding || null);
    } catch (error) {
      console.error('Error loading holding:', error);
    }
  };

  const toggleWatchlist = async () => {
    try {
      if (inWatchlist) {
        await axios.delete(`${BACKEND_URL}/api/watchlist/remove/${symbol}`, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setInWatchlist(false);
        Alert.alert('Success', 'Removed from watchlist');
      } else {
        await axios.post(`${BACKEND_URL}/api/watchlist/add?symbol=${symbol}`, {}, {
          headers: { Authorization: `Bearer ${token}` },
        });
        setInWatchlist(true);
        Alert.alert('Success', 'Added to watchlist');
      }
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Failed to update watchlist');
    }
  };

  const handleBuy = async () => {
    const qty = parseFloat(quantity);
    if (!qty || qty <= 0) {
      Alert.alert('Error', 'Please enter a valid quantity');
      return;
    }

    const totalCost = qty * stock.current_price;
    if (totalCost > (user?.cash_balance || 0)) {
      Alert.alert('Error', 'Insufficient funds');
      return;
    }

    setProcessing(true);
    try {
      await axios.post(
        `${BACKEND_URL}/api/transactions/buy`,
        {
          symbol: symbol,
          type: 'buy',
          quantity: qty,
          price: stock.current_price,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      Alert.alert('Success', `Bought ${qty} shares of ${symbol}`);
      setShowBuyModal(false);
      setQuantity('');
      await refreshUser();
      await loadUserHolding();
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Transaction failed');
    } finally {
      setProcessing(false);
    }
  };

  const handleSell = async () => {
    const qty = parseFloat(quantity);
    if (!qty || qty <= 0) {
      Alert.alert('Error', 'Please enter a valid quantity');
      return;
    }

    if (!userHolding || qty > userHolding.quantity) {
      Alert.alert('Error', 'Insufficient shares to sell');
      return;
    }

    setProcessing(true);
    try {
      await axios.post(
        `${BACKEND_URL}/api/transactions/sell`,
        {
          symbol: symbol,
          type: 'sell',
          quantity: qty,
          price: stock.current_price,
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );

      Alert.alert('Success', `Sold ${qty} shares of ${symbol}`);
      setShowSellModal(false);
      setQuantity('');
      await refreshUser();
      await loadUserHolding();
    } catch (error: any) {
      Alert.alert('Error', error.response?.data?.detail || 'Transaction failed');
    } finally {
      setProcessing(false);
    }
  };

  if (loading) {
    return (
      <View style={styles.loadingContainer}>
        <ActivityIndicator size="large" color="#10B981" />
      </View>
    );
  }

  if (!stock) {
    return (
      <View style={styles.loadingContainer}>
        <Text style={styles.errorText}>Stock not found</Text>
      </View>
    );
  }

  // Prepare chart data (last 7 days)
  const chartData = stock.price_history.map((point: any, index: number) => ({
    value: point.price,
    label: index % 24 === 0 ? new Date(point.timestamp).toLocaleDateString('en-US', { month: 'short', day: 'numeric' }) : '',
  }));

  const isPositive = stock.change_percent >= 0;

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backButton}>
          <Ionicons name="arrow-back" size={24} color="#FFFFFF" />
        </TouchableOpacity>
        <TouchableOpacity onPress={toggleWatchlist} style={styles.watchlistButton}>
          <Ionicons
            name={inWatchlist ? 'star' : 'star-outline'}
            size={24}
            color={inWatchlist ? '#F59E0B' : '#FFFFFF'}
          />
        </TouchableOpacity>
      </View>

      <ScrollView>
        <View style={styles.stockHeader}>
          <Text style={styles.stockSymbol}>{stock.symbol}</Text>
          <Text style={styles.stockName}>{stock.name}</Text>
          <Text style={styles.stockPrice}>${stock.current_price.toFixed(2)}</Text>
          <View style={[styles.changeBadge, isPositive ? styles.changeBadgePositive : styles.changeBadgeNegative]}>
            <Ionicons
              name={isPositive ? 'trending-up' : 'trending-down'}
              size={16}
              color={isPositive ? '#10B981' : '#EF4444'}
            />
            <Text style={[styles.changeText, isPositive ? styles.changeTextPositive : styles.changeTextNegative]}>
              {isPositive ? '+' : ''}{stock.change_amount.toFixed(2)} ({isPositive ? '+' : ''}{stock.change_percent.toFixed(2)}%)
            </Text>
          </View>
        </View>

        {userHolding && (
          <View style={styles.holdingCard}>
            <Text style={styles.holdingTitle}>Your Position</Text>
            <View style={styles.holdingRow}>
              <Text style={styles.holdingLabel}>Shares Owned</Text>
              <Text style={styles.holdingValue}>{userHolding.quantity}</Text>
            </View>
            <View style={styles.holdingRow}>
              <Text style={styles.holdingLabel}>Average Price</Text>
              <Text style={styles.holdingValue}>${userHolding.average_price.toFixed(2)}</Text>
            </View>
            <View style={styles.holdingRow}>
              <Text style={styles.holdingLabel}>Total Value</Text>
              <Text style={styles.holdingValue}>${userHolding.current_value.toFixed(2)}</Text>
            </View>
            <View style={styles.holdingRow}>
              <Text style={styles.holdingLabel}>Profit/Loss</Text>
              <Text style={[styles.holdingValue, userHolding.profit_loss >= 0 ? styles.profitText : styles.lossText]}>
                {userHolding.profit_loss >= 0 ? '+' : ''}${userHolding.profit_loss.toFixed(2)} ({userHolding.profit_loss_percent >= 0 ? '+' : ''}{userHolding.profit_loss_percent.toFixed(2)}%)
              </Text>
            </View>
          </View>
        )}

        <View style={styles.chartSection}>
          <Text style={styles.sectionTitle}>Price Chart (7 Days)</Text>
          <View style={styles.chartContainer}>
            <LineChart
              data={chartData}
              width={300}
              height={200}
              color={isPositive ? '#10B981' : '#EF4444'}
              thickness={2}
              startFillColor={isPositive ? 'rgba(16, 185, 129, 0.3)' : 'rgba(239, 68, 68, 0.3)'}
              endFillColor={isPositive ? 'rgba(16, 185, 129, 0.01)' : 'rgba(239, 68, 68, 0.01)'}
              startOpacity={0.9}
              endOpacity={0.2}
              initialSpacing={0}
              spacing={2}
              backgroundColor="#1E293B"
              hideDataPoints
              areaChart
              yAxisColor="#334155"
              xAxisColor="#334155"
              yAxisTextStyle={{ color: '#94A3B8', fontSize: 10 }}
              xAxisLabelTextStyle={{ color: '#94A3B8', fontSize: 10 }}
              hideRules
            />
          </View>
        </View>

        <View style={styles.statsSection}>
          <Text style={styles.sectionTitle}>Statistics</Text>
          <View style={styles.statsGrid}>
            <View style={styles.statCard}>
              <Text style={styles.statLabel}>Market Cap</Text>
              <Text style={styles.statValue}>{stock.market_cap}</Text>
            </View>
            <View style={styles.statCard}>
              <Text style={styles.statLabel}>Volume</Text>
              <Text style={styles.statValue}>{stock.volume}</Text>
            </View>
            <View style={styles.statCard}>
              <Text style={styles.statLabel}>24h High</Text>
              <Text style={styles.statValue}>${stock.high_24h.toFixed(2)}</Text>
            </View>
            <View style={styles.statCard}>
              <Text style={styles.statLabel}>24h Low</Text>
              <Text style={styles.statValue}>${stock.low_24h.toFixed(2)}</Text>
            </View>
          </View>
        </View>
      </ScrollView>

      <View style={styles.actionsContainer}>
        <TouchableOpacity style={styles.buyButton} onPress={() => setShowBuyModal(true)}>
          <Text style={styles.buttonText}>Buy</Text>
        </TouchableOpacity>
        <TouchableOpacity
          style={[styles.sellButton, !userHolding && styles.buttonDisabled]}
          onPress={() => setShowSellModal(true)}
          disabled={!userHolding}
        >
          <Text style={styles.buttonText}>Sell</Text>
        </TouchableOpacity>
      </View>

      {/* Buy Modal */}
      <Modal visible={showBuyModal} transparent animationType="slide">
        <KeyboardAvoidingView
          behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
          style={styles.modalContainer}
        >
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Buy {symbol}</Text>
              <TouchableOpacity onPress={() => setShowBuyModal(false)}>
                <Ionicons name="close" size={24} color="#FFFFFF" />
              </TouchableOpacity>
            </View>

            <View style={styles.modalBody}>
              <Text style={styles.modalPrice}>Current Price: ${stock.current_price.toFixed(2)}</Text>
              <Text style={styles.modalBalance}>Available: ${user?.cash_balance.toFixed(2)}</Text>

              <Text style={styles.inputLabel}>Quantity</Text>
              <TextInput
                style={styles.input}
                placeholder="Enter number of shares"
                placeholderTextColor="#64748B"
                value={quantity}
                onChangeText={setQuantity}
                keyboardType="numeric"
              />

              {quantity && parseFloat(quantity) > 0 && (
                <View style={styles.totalContainer}>
                  <Text style={styles.totalLabel}>Total Cost</Text>
                  <Text style={styles.totalValue}>
                    ${(parseFloat(quantity) * stock.current_price).toFixed(2)}
                  </Text>
                </View>
              )}

              <TouchableOpacity
                style={[styles.modalButton, processing && styles.buttonDisabled]}
                onPress={handleBuy}
                disabled={processing}
              >
                {processing ? (
                  <ActivityIndicator color="#FFFFFF" />
                ) : (
                  <Text style={styles.buttonText}>Confirm Buy</Text>
                )}
              </TouchableOpacity>
            </View>
          </View>
        </KeyboardAvoidingView>
      </Modal>

      {/* Sell Modal */}
      <Modal visible={showSellModal} transparent animationType="slide">
        <KeyboardAvoidingView
          behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
          style={styles.modalContainer}
        >
          <View style={styles.modalContent}>
            <View style={styles.modalHeader}>
              <Text style={styles.modalTitle}>Sell {symbol}</Text>
              <TouchableOpacity onPress={() => setShowSellModal(false)}>
                <Ionicons name="close" size={24} color="#FFFFFF" />
              </TouchableOpacity>
            </View>

            <View style={styles.modalBody}>
              <Text style={styles.modalPrice}>Current Price: ${stock.current_price.toFixed(2)}</Text>
              {userHolding && (
                <Text style={styles.modalBalance}>Available: {userHolding.quantity} shares</Text>
              )}

              <Text style={styles.inputLabel}>Quantity</Text>
              <TextInput
                style={styles.input}
                placeholder="Enter number of shares"
                placeholderTextColor="#64748B"
                value={quantity}
                onChangeText={setQuantity}
                keyboardType="numeric"
              />

              {quantity && parseFloat(quantity) > 0 && (
                <View style={styles.totalContainer}>
                  <Text style={styles.totalLabel}>Total Proceeds</Text>
                  <Text style={styles.totalValue}>
                    ${(parseFloat(quantity) * stock.current_price).toFixed(2)}
                  </Text>
                </View>
              )}

              <TouchableOpacity
                style={[styles.modalButton, styles.sellModalButton, processing && styles.buttonDisabled]}
                onPress={handleSell}
                disabled={processing}
              >
                {processing ? (
                  <ActivityIndicator color="#FFFFFF" />
                ) : (
                  <Text style={styles.buttonText}>Confirm Sell</Text>
                )}
              </TouchableOpacity>
            </View>
          </View>
        </KeyboardAvoidingView>
      </Modal>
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
  errorText: {
    color: '#EF4444',
    fontSize: 16,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingVertical: 16,
  },
  backButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#1E293B',
    alignItems: 'center',
    justifyContent: 'center',
  },
  watchlistButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: '#1E293B',
    alignItems: 'center',
    justifyContent: 'center',
  },
  stockHeader: {
    paddingHorizontal: 20,
    paddingBottom: 24,
    alignItems: 'center',
  },
  stockSymbol: {
    fontSize: 28,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  stockName: {
    fontSize: 16,
    color: '#94A3B8',
    marginTop: 4,
  },
  stockPrice: {
    fontSize: 40,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginTop: 16,
  },
  changeBadge: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 8,
    marginTop: 8,
    gap: 6,
  },
  changeBadgePositive: {
    backgroundColor: 'rgba(16, 185, 129, 0.1)',
  },
  changeBadgeNegative: {
    backgroundColor: 'rgba(239, 68, 68, 0.1)',
  },
  changeText: {
    fontSize: 14,
    fontWeight: '600',
  },
  changeTextPositive: {
    color: '#10B981',
  },
  changeTextNegative: {
    color: '#EF4444',
  },
  holdingCard: {
    backgroundColor: '#1E293B',
    marginHorizontal: 20,
    marginBottom: 24,
    padding: 20,
    borderRadius: 16,
  },
  holdingTitle: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#FFFFFF',
    marginBottom: 16,
  },
  holdingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    marginBottom: 12,
  },
  holdingLabel: {
    fontSize: 14,
    color: '#94A3B8',
  },
  holdingValue: {
    fontSize: 14,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  profitText: {
    color: '#10B981',
  },
  lossText: {
    color: '#EF4444',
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
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 16,
    alignItems: 'center',
  },
  statsSection: {
    paddingHorizontal: 20,
    marginBottom: 100,
  },
  statsGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 12,
  },
  statCard: {
    backgroundColor: '#1E293B',
    padding: 16,
    borderRadius: 12,
    flex: 1,
    minWidth: '45%',
  },
  statLabel: {
    fontSize: 12,
    color: '#94A3B8',
    marginBottom: 8,
  },
  statValue: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  actionsContainer: {
    position: 'absolute',
    bottom: 0,
    left: 0,
    right: 0,
    flexDirection: 'row',
    paddingHorizontal: 20,
    paddingVertical: 16,
    backgroundColor: '#0F172A',
    borderTopWidth: 1,
    borderTopColor: '#1E293B',
    gap: 12,
  },
  buyButton: {
    flex: 1,
    backgroundColor: '#10B981',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  sellButton: {
    flex: 1,
    backgroundColor: '#EF4444',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  buttonDisabled: {
    opacity: 0.5,
  },
  buttonText: {
    fontSize: 16,
    fontWeight: '600',
    color: '#FFFFFF',
  },
  modalContainer: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.7)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: '#1E293B',
    borderTopLeftRadius: 24,
    borderTopRightRadius: 24,
    paddingBottom: 40,
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#334155',
  },
  modalTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  modalBody: {
    padding: 20,
  },
  modalPrice: {
    fontSize: 16,
    color: '#FFFFFF',
    marginBottom: 8,
  },
  modalBalance: {
    fontSize: 14,
    color: '#94A3B8',
    marginBottom: 24,
  },
  inputLabel: {
    fontSize: 14,
    fontWeight: '600',
    color: '#FFFFFF',
    marginBottom: 8,
  },
  input: {
    backgroundColor: '#0F172A',
    borderWidth: 1,
    borderColor: '#334155',
    borderRadius: 12,
    padding: 16,
    fontSize: 16,
    color: '#FFFFFF',
    marginBottom: 16,
  },
  totalContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    backgroundColor: '#0F172A',
    padding: 16,
    borderRadius: 12,
    marginBottom: 24,
  },
  totalLabel: {
    fontSize: 16,
    color: '#94A3B8',
  },
  totalValue: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#FFFFFF',
  },
  modalButton: {
    backgroundColor: '#10B981',
    paddingVertical: 16,
    borderRadius: 12,
    alignItems: 'center',
  },
  sellModalButton: {
    backgroundColor: '#EF4444',
  },
});
