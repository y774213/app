import React from 'react';
import { View, Text, StyleSheet, TouchableOpacity, Image } from 'react-native';
import { Ionicons } from '@expo/vector-icons';
import { useLanguage } from '../context/LanguageContext';
import { Category } from '../types';

interface CategoryCardProps {
  category: Category;
  onPress: () => void;
}

export default function CategoryCard({ category, onPress }: CategoryCardProps) {
  const { language, isRTL } = useLanguage();
  
  const name = language === 'ar' ? category.name_ar : category.name_en;
  const description = language === 'ar' ? category.description_ar : category.description_en;

  return (
    <TouchableOpacity style={styles.container} onPress={onPress} activeOpacity={0.8}>
      <View style={styles.imageContainer}>
        {category.image_url ? (
          <Image
            source={{ uri: category.image_url }}
            style={styles.image}
            resizeMode="cover"
          />
        ) : (
          <View style={styles.placeholderImage}>
            <Ionicons name="grid-outline" size={40} color="#D4A574" />
          </View>
        )}
      </View>
      <View style={[styles.info, isRTL && styles.infoRTL]}>
        <Text style={[styles.name, isRTL && styles.textRTL]}>{name}</Text>
        {description && (
          <Text style={[styles.description, isRTL && styles.textRTL]} numberOfLines={2}>
            {description}
          </Text>
        )}
      </View>
      <View style={styles.arrow}>
        <Ionicons name={isRTL ? "chevron-back" : "chevron-forward"} size={24} color="#D4A574" />
      </View>
    </TouchableOpacity>
  );
}

const styles = StyleSheet.create({
  container: {
    flexDirection: 'row',
    backgroundColor: '#fff',
    borderRadius: 12,
    marginBottom: 12,
    padding: 12,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.1,
    shadowRadius: 4,
    elevation: 3,
    alignItems: 'center',
  },
  imageContainer: {
    width: 80,
    height: 80,
    borderRadius: 8,
    overflow: 'hidden',
    backgroundColor: '#f5f5f5',
  },
  image: {
    width: '100%',
    height: '100%',
  },
  placeholderImage: {
    width: '100%',
    height: '100%',
    justifyContent: 'center',
    alignItems: 'center',
    backgroundColor: '#FFF8F0',
  },
  info: {
    flex: 1,
    marginLeft: 12,
  },
  infoRTL: {
    marginLeft: 0,
    marginRight: 12,
    alignItems: 'flex-end',
  },
  name: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    marginBottom: 4,
  },
  description: {
    fontSize: 12,
    color: '#666',
    lineHeight: 18,
  },
  textRTL: {
    textAlign: 'right',
  },
  arrow: {
    padding: 8,
  },
});
