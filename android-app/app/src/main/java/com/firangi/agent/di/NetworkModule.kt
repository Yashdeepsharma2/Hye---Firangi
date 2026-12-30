package com.firangi.agent.di

import com.firangi.agent.BuildConfig
import com.firangi.agent.core.network.ApiNetwork
import dagger.Module
import dagger.Provides
import dagger.hilt.InstallIn
import dagger.hilt.components.SingletonComponent
import javax.inject.Singleton
import okhttp3.OkHttpClient

@Module
@InstallIn(SingletonComponent::class)
object NetworkModule {
    @Provides
    @Singleton
    fun provideBackendClient(): OkHttpClient = ApiNetwork.create(
        BuildConfig.API_BASE_URL, BuildConfig.API_PIN_PRIMARY, BuildConfig.API_PIN_BACKUP,
    )
}
