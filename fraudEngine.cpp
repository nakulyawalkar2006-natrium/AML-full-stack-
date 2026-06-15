#include "fraudEngine.h"

bool FraudEngine::detectSmurfing(uint32_t account_no,const BankGraph& bg,double reporting_threshold,uint64_t window_secs)
{
    if(!bg.accountExits(account_no)) return false;

    const auto& ogTransactions=bg.getOutgoingTransactions(account_no);
    deque<transaction> window;
    double running_sum=0;
    
    for(const auto& txn:ogTransactions)
    {
        window.push_back(txn);
        running_sum+=txn.amount;

        while(!window.empty() && (txn.timestamp-window.front().timestamp>window_secs))
        {
            running_sum-=window.front().amount;
            window.pop_front();
        }

        if(running_sum>=(reporting_threshold*0.95) && running_sum<reporting_threshold)
        {
            if(window.size()>=4) return true;
        }
    }
    return false;
}


void FraudEngine::findCyclesDFS(uint32_t account_no,const BankGraph& bg,unordered_map<uint32_t,bool>& visited,unordered_map<uint32_t,bool>& recStack,vector<uint32_t>& current_path,vector<vector<uint32_t>>& detected_loops)
{
    visited[account_no]=true;
    recStack[account_no]=true;
    current_path.push_back(account_no);
    const auto& ogTransactions=bg.getOutgoingTransactions(account_no);
    for(const auto& txn : ogTransactions)
    {
        uint32_t neighbour=txn.destination_id;
        if(!bg.canTransact(neighbour) && bg.getAccount(neighbour).account_status==CLOSED)
        {
            continue;
        }

        if(recStack[neighbour])
        {
            vector<uint32_t> graphCycle;
            auto it=current_path.begin();
            while(it!=current_path.end() && *it!=neighbour) it++;
            while(it!=current_path.end())\
            {
                graphCycle.push_back(*it);
                it++;
            }
            graphCycle.push_back(neighbour);
            detected_loops.push_back(graphCycle);
        }
        else if(!visited[neighbour])
        {
            findCyclesDFS(neighbour,bg,visited,recStack,current_path,detected_loops);
        }
    }
    current_path.pop_back();
    recStack[account_no]=false;
}


vector<vector<uint32_t>> FraudEngine::detectCircularLaundering(const BankGraph& bg)
{
    vector<uint32_t> account_nos=bg.getAllAccountNo();
    unordered_map<uint32_t,bool> visited;
    unordered_map<uint32_t,bool> recStack;
    vector<uint32_t> current_path;
    vector<vector<uint32_t>> detected_loops;

    for(uint32_t accNo : account_nos)
    {
        visited[accNo]=false;
        recStack[accNo]=false;
    }

    for(uint32_t accNo : account_nos)
    {
       if(!visited[accNo]) 
       {
            findCyclesDFS(accNo,bg,visited,recStack,current_path,detected_loops);
       }
    }
    return detected_loops;
}


bool FraudEngine::detectLayeringPath(uint32_t high_risk_src,uint32_t target_dest,const BankGraph& bg,uint64_t max_time_delta_secs)
{
    if(!bg.accountExits(high_risk_src) || !bg.accountExits(target_dest)) return false;

    deque<pair<uint32_t,uint64_t>> q; //bfs  
    unordered_map<uint32_t,uint64_t> earliest_visit_time;

    q.push_back({high_risk_src,0});
    earliest_visit_time[high_risk_src]=0;
    while(!q.empty())
    {
        auto current_node=q.front().first;
        auto arrival_time=q.front().second;
        q.pop_front();
        if(current_node==target_dest) return true;

        const auto& outgoingTxn=bg.getOutgoingTransactions(current_node);
        for(const auto& txn : outgoingTxn)
        {
            if(txn.timestamp>=arrival_time)
            {
                uint64_t path_duration=txn.timestamp-arrival_time;
                if(arrival_time!=0 && path_duration>max_time_delta_secs) continue;
                if(earliest_visit_time.find(txn.destination_id)==earliest_visit_time.end() || txn.timestamp<earliest_visit_time[txn.destination_id])
                {
                    earliest_visit_time[txn.destination_id]=txn.timestamp;
                    q.push_back({txn.destination_id,txn.timestamp});
                }
            }
        }
    }

    return false;
}


double FraudEngine::calculateAndUpdateZScore(uint32_t account_no,BankGraph& bg,double new_amount)
{
    if(!bg.accountExits(account_no)) return 0.0;

    const auto& accountNode=bg.getAccount(account_no);
    if(accountNode.txn_count<2) return 0.0;

    double variance=accountNode.running_m2/(accountNode.txn_count-1);
    double std_dev=sqrt(variance);
    if(std_dev==0.0)
    {
        if(new_amount==accountNode.running_mean) return 0.0;
        else return 99.0;
    }

    double z_score=abs(new_amount-accountNode.running_mean)/std_dev;
    return z_score;
}


double FraudEngine::calculateProximityRisk(uint32_t account_no,const BankGraph& bg)
{
    if(!bg.accountExits(account_no)) return 0.0;
    deque<pair<uint32_t,int>> q;
    unordered_set<uint32_t> visited;

    q.push_back({account_no,0});
    visited.insert(account_no);

    double cumulative_risk_penalty=0.0;
    while(!q.empty())
    {
        auto current_acc=q.front().first;
        auto dist=q.front().second;
        q.pop_front();
        if(dist>3) break;

        if(dist>0 && bg.getAccount(current_acc).account_status==SUSPENDED)
        {
            cumulative_risk_penalty+=(1.0/dist);
        }

        const auto& outgoingTxn=bg.getOutgoingTransactions(current_acc);
        for(const auto& txn : outgoingTxn)
        {
            if(visited.find(txn.destination_id)==visited.end())
            {
                visited.insert(txn.destination_id);
                q.push_back({txn.destination_id,dist+1});
            }
        }
    }
    return cumulative_risk_penalty;
 }