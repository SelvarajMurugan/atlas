import {configureStore,createSlice,type PayloadAction} from '@reduxjs/toolkit';
const journey=createSlice({name:'journey',initialState:{scenario:'success',step:0,playing:false,selected:''},reducers:{
  scenario(s,a:PayloadAction<string>){s.scenario=a.payload;s.step=0;s.playing=false;s.selected='';},
  step(s,a:PayloadAction<number>){s.step=a.payload;s.selected='';},
  play(s,a:PayloadAction<boolean>){s.playing=a.payload;},
  select(s,a:PayloadAction<string>){s.selected=a.payload;s.playing=false;},
  reset(s){s.step=0;s.selected='';s.playing=false;}
}});
export const actions=journey.actions;export const store=configureStore({reducer:{journey:journey.reducer}});export type State=ReturnType<typeof store.getState>;export type Dispatch=typeof store.dispatch;
