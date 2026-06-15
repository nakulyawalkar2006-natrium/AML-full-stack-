#ifndef FRAUDENGINE_H
#define FRAUDENGINE_H

#include "bankGraph.h"

class FraudEngine {
    private:
    static void findCyclesDFS(uint32_t account_no,const BankGraph& bg,unordered_map<uint32_t,bool>& visited,unordered_map<uint32_t,bool>& recStack,vector<uint32_t>& current_path,vector<vector<uint32_t>>& detected_loops);
    public:
    static bool detectSmurfing(uint32_t account_no,const BankGraph& bg,double reporting_threshold,uint64_t window_secs);
    static vector<vector<uint32_t>> detectCircularLaundering(const BankGraph& bg);
    static bool detectLayeringPath(uint32_t high_risk_src,uint32_t target_dest,const BankGraph& bg,uint64_t max_time_delta_secs);
    static double calculateAndUpdateZScore(uint32_t account_no,BankGraph& bg,double new_amount);
    static double calculateProximityRisk(uint32_t account_no,const BankGraph& bg);

};

#endif